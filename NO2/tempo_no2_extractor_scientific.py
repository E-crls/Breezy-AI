"""
TEMPO NO₂ Extractor com Conversão Científica Rigorosa
Usa método DU → ppb → μg/m³ com física completa
Integra temperatura do NASA POWER como callback
"""

import earthaccess
import h5py
import numpy as np
import pandas as pd
import os
import sys
from datetime import datetime, timedelta
from typing import Optional
import requests

# Importar módulo de conversão científica
from no2_scientific_conversion import column_to_surface_concentration


class TEMPONO2ExtractorScientific:
    """
    Extrator de NO₂ do TEMPO com conversão científica rigorosa
    """
    
    def __init__(self, nasa_username: str, nasa_password: str):
        """
        Args:
            nasa_username: Username NASA Earthdata
            nasa_password: Password NASA Earthdata
        """
        self.nasa_username = nasa_username
        self.nasa_password = nasa_password
        self.M_NO2 = 46.0055  # g/mol
        
        # Autenticar
        os.environ['EARTHDATA_USERNAME'] = nasa_username
        os.environ['EARTHDATA_PASSWORD'] = nasa_password
        earthaccess.login()
    
    def _get_temperature_from_power(
        self,
        lat: float,
        lon: float,
        target_date: datetime
    ) -> Optional[float]:
        """
        Busca temperatura do NASA POWER para usar na conversão
        
        Args:
            lat: Latitude
            lon: Longitude
            target_date: Data alvo
        
        Returns:
            Temperatura em Kelvin ou None
        """
        try:
            # Buscar últimos 5 dias para aumentar chance de sucesso
            end_date = target_date.strftime("%Y%m%d")
            start_date = (target_date - timedelta(days=5)).strftime("%Y%m%d")
            
            url = "https://power.larc.nasa.gov/api/temporal/hourly/point"
            params = {
                "latitude": lat,
                "longitude": lon,
                "parameters": "T2M",
                "community": "SB",
                "start": start_date,
                "end": end_date,
                "time-standard": "UTC",
                "format": "JSON"
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            # Extrair série temporal
            series = data.get("properties", {}).get("parameter", {}).get("T2M", {})
            
            if not series:
                return None
            
            # Pegar último valor válido
            valid_temps = []
            for timestamp, temp in series.items():
                if temp is not None and temp != -999.0:
                    try:
                        valid_temps.append((timestamp, float(temp)))
                    except:
                        continue
            
            if not valid_temps:
                return None
            
            # Último valor válido
            _, temp_celsius = max(valid_temps, key=lambda x: x[0])
            
            # Converter para Kelvin
            temp_kelvin = temp_celsius + 273.15
            
            print(f"      🌡️  Temperatura POWER: {temp_celsius:.1f}°C ({temp_kelvin:.1f}K)")
            
            return temp_kelvin
            
        except Exception as e:
            print(f"      ⚠️  Erro ao buscar temperatura: {e}")
            return None
    
    def extract_no2_timeseries(
        self,
        lat: float,
        lon: float,
        start_datetime: datetime,
        end_datetime: datetime,
        use_rigorous_conversion: bool = True
    ) -> pd.DataFrame:
        """
        Extrai série temporal de NO₂ do TEMPO com conversão científica
        
        Args:
            lat: Latitude
            lon: Longitude
            start_datetime: Data/hora inicial
            end_datetime: Data/hora final
            use_rigorous_conversion: Se True, usa conversão DU rigorosa
        
        Returns:
            DataFrame com colunas:
            - timestamp: datetime
            - no2_ug_m3: concentração em μg/m³
            - no2_ppb: concentração em ppb
            - column_du: coluna em DU
            - quality_flag: qualidade do dado
            - conversion_method: método usado
        """
        print(f"🛰️  Extraindo NO₂ TEMPO NRT (Conversão Científica)...")
        print(f"   Período: {start_datetime} a {end_datetime}")
        print(f"   Localização: ({lat}, {lon})")
        
        # Buscar granules
        granules = earthaccess.search_data(
            short_name='TEMPO_NO2_L3_V03',
            temporal=(start_datetime, end_datetime),
            count=1000
        )
        
        print(f"   Encontrados: {len(granules)} granules")
        
        if not granules:
            print("   ⚠️  Nenhum granule encontrado")
            return pd.DataFrame(columns=[
                'timestamp', 'no2_ug_m3', 'no2_ppb', 'column_du', 
                'quality_flag', 'conversion_method'
            ])
        
        # Processar cada granule
        results = []
        
        for i, granule in enumerate(granules):
            try:
                granule_id = granule['umm']['GranuleUR']
                print(f"   [{i+1}/{len(granules)}] Processando: {granule_id}")
                
                # Baixar
                files = earthaccess.download(granule, local_path="/tmp")
                if not files:
                    continue
                
                file_path = files[0]
                
                # Abrir com h5py
                with h5py.File(file_path, 'r') as f:
                    # Encontrar pixel mais próximo
                    lats = f['latitude'][:]
                    lons = f['longitude'][:]
                    lat_idx = np.abs(lats - lat).argmin()
                    lon_idx = np.abs(lons - lon).argmin()
                    
                    # Extrair timestamp
                    time_seconds = f['time'][0]
                    time_val = pd.to_datetime('1980-01-06') + pd.Timedelta(seconds=float(time_seconds))
                    
                    # Extrair dados do pixel
                    column_trop = f['product/vertical_column_troposphere'][0, lat_idx, lon_idx]
                    pbl_height = f['support_data/pbl_height'][0, lat_idx, lon_idx]
                    surface_pressure = f['support_data/surface_pressure'][0, lat_idx, lon_idx]
                
                # Validar dados
                if np.isnan(column_trop) or column_trop < 0:
                    print(f"      ⚠️  Coluna inválida: {column_trop}")
                    os.remove(file_path)
                    continue
                
                # Valores padrão se necessário
                if pbl_height <= 0 or pbl_height > 10000:
                    print(f"      ⚠️  PBL inválida: {pbl_height}, usando padrão")
                    pbl_height = 1000.0  # m
                
                if np.isnan(surface_pressure) or surface_pressure <= 0:
                    print(f"      ⚠️  Pressão inválida: {surface_pressure}, usando padrão")
                    surface_pressure = 1013.25  # hPa
                
                # ============================================================
                # BUSCAR TEMPERATURA DO POWER
                # ============================================================
                temperature_k = self._get_temperature_from_power(lat, lon, time_val)
                
                if temperature_k is None:
                    print(f"      ⚠️  Temperatura não disponível, usando padrão (15°C)")
                    temperature_k = 288.15  # 15°C
                
                # ============================================================
                # CONVERSÃO CIENTÍFICA RIGOROSA
                # ============================================================
                conversion_result = column_to_surface_concentration(
                    column_molec_cm2=column_trop,
                    pbl_height_m=pbl_height,
                    surface_pressure_hpa=surface_pressure,
                    surface_temperature_k=temperature_k,
                    use_du_method=use_rigorous_conversion
                )
                
                no2_ppb = conversion_result['concentration_ppb']
                no2_ug_m3 = conversion_result['concentration_ug_m3']
                column_du = conversion_result['column_du']
                method = conversion_result['method']
                
                print(f"      ✅ NO₂: {no2_ppb:.2f} ppb ({no2_ug_m3:.2f} μg/m³)")
                print(f"      📊 Coluna: {column_du:.2f} DU")
                print(f"      🔬 Método: {method}")
                
                results.append({
                    'timestamp': time_val,
                    'no2_ug_m3': no2_ug_m3,
                    'no2_ppb': no2_ppb,
                    'column_du': column_du,
                    'pbl_height_m': pbl_height,
                    'surface_pressure_hpa': surface_pressure,
                    'surface_temperature_k': temperature_k,
                    'quality_flag': 'good',
                    'conversion_method': method
                })
                
                # Limpar
                os.remove(file_path)
                
            except Exception as e:
                print(f"      ❌ Erro: {str(e)}")
                continue
        
        # Criar DataFrame
        df = pd.DataFrame(results)
        
        if len(df) > 0:
            df = df.sort_values('timestamp').reset_index(drop=True)
            print(f"   ✅ Extraídos: {len(df)} pontos")
        else:
            print(f"   ⚠️  Nenhum dado válido extraído")
        
        return df


# ============================================================================
# TESTE
# ============================================================================

def test_extraction():
    """Teste do extrator com conversão científica"""
    print("=" * 80)
    print("🧪 TESTE: EXTRATOR TEMPO NO₂ COM CONVERSÃO CIENTÍFICA RIGOROSA")
    print("=" * 80)
    
    extractor = TEMPONO2ExtractorScientific(
        nasa_username="RSON",
        nasa_password="aHag7EbfcN4rpng."
    )
    
    # Los Angeles
    lat = 34.0522
    lon = -118.2437
    
    # Últimas 3 horas
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=3)
    
    # Extrair
    df = extractor.extract_no2_timeseries(
        lat, lon, start_time, end_time,
        use_rigorous_conversion=True
    )
    
    print("\n📊 RESULTADOS:")
    if len(df) > 0:
        print(df[['timestamp', 'no2_ppb', 'no2_ug_m3', 'column_du', 'conversion_method']])
        
        print(f"\n📈 ESTATÍSTICAS:")
        print(f"   Média: {df['no2_ug_m3'].mean():.2f} μg/m³ ({df['no2_ppb'].mean():.2f} ppb)")
        print(f"   Mín: {df['no2_ug_m3'].min():.2f} μg/m³")
        print(f"   Máx: {df['no2_ug_m3'].max():.2f} μg/m³")
        
        # Salvar
        output_file = "/home/ubuntu/test_tempo_no2_scientific.csv"
        df.to_csv(output_file, index=False)
        print(f"\n✅ Salvo: {output_file}")
    else:
        print("   ⚠️  Nenhum dado disponível")


if __name__ == "__main__":
    test_extraction()
