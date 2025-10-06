"""
Extrator OpenAQ FINAL - Versão Corrigida
Usa datetime_from/datetime_to e paginação
Busca estação mais próxima usando CSV de referência
"""
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional
from math import radians, sin, cos, sqrt, atan2


class OpenAQExtractor:
    """Extrator de dados OpenAQ com busca por proximidade"""
    
    def __init__(self, api_key: str, stations_csv_path: str):
        """
        Args:
            api_key: API Key OpenAQ
            stations_csv_path: Caminho para CSV de referência de estações
        """
        self.api_key = api_key
        self.base_url = "https://api.openaq.org/v3"
        self.session = requests.Session()
        self.session.headers.update({"X-API-Key": self.api_key})
        
        # Carregar CSV de estações
        self.stations_df = pd.read_csv(stations_csv_path)
        print(f"   📋 Carregadas {len(self.stations_df)} estações de referência")
    
    def extract_data(
        self,
        lat: float,
        lon: float,
        parameter: str,
        start_datetime: datetime,
        end_datetime: datetime,
        max_distance_km: float = 100.0
    ) -> pd.DataFrame:
        """
        Extrai dados OpenAQ para um parâmetro
        
        Args:
            lat: Latitude
            lon: Longitude
            parameter: 'no2', 'o3' ou 'hcho'
            start_datetime: Data/hora inicial (UTC, timezone-naive)
            end_datetime: Data/hora final (UTC, timezone-naive)
            max_distance_km: Distância máxima em km
        
        Returns:
            DataFrame com colunas: timestamp (timezone-naive UTC), value
        """
        print(f"🏢 Extraindo {parameter.upper()} de OpenAQ")
        print(f"   📍 Localização: ({lat}, {lon})")
        print(f"   📅 Período: {start_datetime.strftime('%Y-%m-%d %H:%M')} - {end_datetime.strftime('%Y-%m-%d %H:%M')}")
        
        # 1. Encontrar estações próximas com o parâmetro
        nearby_stations = self._find_nearby_stations(lat, lon, parameter, max_distance_km)
        
        if nearby_stations.empty:
            print(f"   ⚠️  Nenhuma estação {parameter.upper()} encontrada em {max_distance_km}km")
            return pd.DataFrame(columns=["timestamp", "value"])
        
        print(f"   ✅ Encontradas {len(nearby_stations)} estações próximas")
        print(f"   📍 Mais próxima: {nearby_stations.iloc[0]['location_name']} ({nearby_stations.iloc[0]['distance_km']:.1f}km)")
        
        # 2. Tentar extrair dados das estações (em ordem de proximidade)
        for idx, station in nearby_stations.iterrows():
            sensor_ids_value = station[f"{parameter}_sensor_ids"]
            
            # Verificar se é NaN
            if pd.isna(sensor_ids_value):
                continue
            
            # Converter para lista de IDs
            sensor_ids = []
            
            if isinstance(sensor_ids_value, (int, float)):
                # Se for número único
                sensor_ids = [int(sensor_ids_value)]
            elif isinstance(sensor_ids_value, str):
                # Se for string com IDs separados por vírgula
                sensor_ids_str = sensor_ids_value.strip()
                if sensor_ids_str:
                    sensor_ids = [int(float(sid.strip())) for sid in sensor_ids_str.split(",")]
            
            if not sensor_ids:
                continue
            
            print(f"   🔬 Tentando estação: {station['location_name']} ({len(sensor_ids)} sensores)")
            
            # Tentar cada sensor
            for sensor_id in sensor_ids:
                measurements = self._get_sensor_measurements(
                    sensor_id,
                    start_datetime,
                    end_datetime
                )
                
                if not measurements.empty:
                    print(f"      ✅ Sensor {sensor_id}: {len(measurements)} medições")
                    return measurements
                else:
                    print(f"      ⚠️  Sensor {sensor_id}: sem dados no período")
        
        print(f"   ⚠️  Nenhuma estação com dados no período")
        return pd.DataFrame(columns=["timestamp", "value"])
    
    def _find_nearby_stations(
        self,
        lat: float,
        lon: float,
        parameter: str,
        max_distance_km: float
    ) -> pd.DataFrame:
        """Encontra estações próximas com o parâmetro desejado"""
        
        # Filtrar estações com o parâmetro
        param_col = f"has_{parameter}"
        stations_with_param = self.stations_df[self.stations_df[param_col] == True].copy()
        
        if stations_with_param.empty:
            return pd.DataFrame()
        
        # Calcular distâncias
        stations_with_param["distance_km"] = stations_with_param.apply(
            lambda row: self._haversine_distance(lat, lon, row["latitude"], row["longitude"]),
            axis=1
        )
        
        # Filtrar por distância máxima
        nearby = stations_with_param[stations_with_param["distance_km"] <= max_distance_km]
        
        # Ordenar por distância
        nearby = nearby.sort_values("distance_km").reset_index(drop=True)
        
        return nearby
    
    def _get_sensor_measurements(
        self,
        sensor_id: int,
        start_datetime: datetime,
        end_datetime: datetime
    ) -> pd.DataFrame:
        """
        Extrai medições horárias de um sensor com paginação
        
        CORREÇÃO: Usa datetime_from e datetime_to (não date_from/date_to!)
        
        Returns:
            DataFrame com colunas: timestamp (timezone-naive UTC), value
        """
        url = f"{self.base_url}/sensors/{sensor_id}/hours"
        
        params = {
            "datetime_from": start_datetime.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "datetime_to": end_datetime.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "limit": 1000
        }
        
        all_measurements = []
        page = 1
        
        while True:
            params["page"] = page
            
            try:
                response = self.session.get(url, params=params, timeout=30)
                response.raise_for_status()
                data = response.json()
                
                results = data.get("results", [])
                
                if not results:
                    break
                
                all_measurements.extend(results)
                
                # Verificar se há mais páginas
                meta = data.get("meta", {})
                found = meta.get("found", 0)
                
                if isinstance(found, str) and found.startswith(">"):
                    page += 1
                elif isinstance(found, int) and found > len(all_measurements):
                    page += 1
                else:
                    break
            
            except Exception as e:
                break
        
        if not all_measurements:
            return pd.DataFrame(columns=["timestamp", "value"])
        
        # Processar medições
        data_list = []
        for m in all_measurements:
            period = m.get("period", {})
            datetime_to = period.get("datetimeTo", {})
            timestamp_str = datetime_to.get("utc", "")
            value = m.get("value")
            parameter_info = m.get("parameter", {})
            unit = parameter_info.get("units", "")
            
            if timestamp_str and value is not None:
                # Parse datetime e converter para naive UTC
                dt = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
                dt_naive = dt.replace(tzinfo=None)
                
                # Converter unidade ppm → μg/m³
                # NO₂: 1 ppm = 1880 μg/m³
                # O₃: 1 ppm = 1960 μg/m³
                # HCHO: 1 ppm = 1230 μg/m³
                if unit.lower() == "ppm":
                    param_name_lower = parameter_info.get("name", "").lower()
                    if "no2" in param_name_lower:
                        value = value * 1880
                    elif "o3" in param_name_lower:
                        value = value * 1960
                    elif "hcho" in param_name_lower or "ch2o" in param_name_lower:
                        value = value * 1230
                
                data_list.append({
                    "timestamp": dt_naive,
                    "value": value
                })
        
        if not data_list:
            return pd.DataFrame(columns=["timestamp", "value"])
        
        df = pd.DataFrame(data_list)
        
        # Remover duplicatas e ordenar
        df = df.drop_duplicates(subset=["timestamp"])
        df = df.sort_values("timestamp").reset_index(drop=True)
        
        return df
    
    @staticmethod
    def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calcula distância em km entre dois pontos"""
        R = 6371.0  # Raio da Terra em km
        
        lat1_rad = radians(lat1)
        lon1_rad = radians(lon1)
        lat2_rad = radians(lat2)
        lon2_rad = radians(lon2)
        
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = sin(dlat / 2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2)**2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        
        return R * c
