"""
Extrator TEMPO O₃ - Versão Rigorosa
Extrai dados de ozônio troposférico do satélite TEMPO da NASA
Baseado no extrator NO₂ com adaptações para O₃
"""

import os
import earthaccess
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, Tuple


class TEMPOO3Extractor:
    """Extrator de dados de O₃ do satélite TEMPO"""
    
    # Constantes para conversão
    AVOGADRO = 6.022e23  # moléculas/mol
    MOLAR_MASS_O3 = 48.0  # g/mol
    
    def __init__(self, username: str, password: str):
        """
        Inicializa o extrator TEMPO O₃
        
        Args:
            username: Username NASA Earthdata
            password: Password NASA Earthdata
        """
        os.environ["EARTHDATA_USERNAME"] = username
        os.environ["EARTHDATA_PASSWORD"] = password
        self.auth = earthaccess.login()
    
    def _search_granules(self, start_datetime: datetime, end_datetime: datetime) -> list:
        """
        Busca granules TEMPO O₃ NRT
        
        Args:
            start_datetime: Data/hora inicial (UTC)
            end_datetime: Data/hora final (UTC)
        
        Returns:
            Lista de granules encontrados
        """
        # Dataset TEMPO O₃ NRT
        short_name = "TEMPO_O3TOT_L2_V03"
        
        # Buscar granules
        granules = earthaccess.search_data(
            short_name=short_name,
            temporal=(start_datetime, end_datetime)
        )
        
        return granules
    
    def _extract_value_from_granule(
        self, 
        granule, 
        lat: float, 
        lon: float
    ) -> Optional[Tuple[datetime, float]]:
        """
        Extrai valor de O₃ de um granule para uma localização específica
        
        Args:
            granule: Granule TEMPO
            lat: Latitude
            lon: Longitude
        
        Returns:
            Tupla (timestamp, valor_ug_m3) ou None se não houver dados
        """
        try:
            # Abrir granule
            files = earthaccess.open([granule])
            if not files:
                return None
            
            ds = files[0]
            
            # Extrair coordenadas
            lats = ds['latitude'][:]
            lons = ds['longitude'][:]
            
            # Encontrar pixel mais próximo
            distances = np.sqrt((lats - lat)**2 + (lons - lon)**2)
            min_idx = np.unravel_index(np.argmin(distances), distances.shape)
            
            # Extrair coluna total de O₃
            o3_column = ds['vertical_column_total'][min_idx]
            
            # Verificar qualidade
            quality_flag = ds['main_data_quality_flag'][min_idx]
            
            # Aceitar apenas qualidade boa (0) ou média (1)
            if quality_flag > 1:
                return None
            
            # Verificar se é valor válido
            if np.isnan(o3_column) or o3_column <= 0:
                return None
            
            # Extrair timestamp
            time_coverage_start = ds.attrs.get('time_coverage_start', '')
            if time_coverage_start:
                timestamp = datetime.fromisoformat(time_coverage_start.replace('Z', '+00:00'))
                timestamp = timestamp.replace(tzinfo=None)  # Remover timezone
            else:
                timestamp = datetime.utcnow()
            
            # Converter de molec/cm² para μg/m³
            # Assumindo altura de mistura típica de 1000m
            o3_ug_m3 = self._convert_column_to_surface(o3_column)
            
            return (timestamp, o3_ug_m3)
        
        except Exception as e:
            print(f"      ⚠️  Erro ao processar granule: {e}")
            return None
    
    def _convert_column_to_surface(self, column_molec_cm2: float) -> float:
        """
        Converte coluna total de O₃ para concentração superficial
        
        Args:
            column_molec_cm2: Coluna total em moléculas/cm²
        
        Returns:
            Concentração superficial em μg/m³
        """
        # Altura de mistura típica (metros)
        mixing_height_m = 1000.0
        
        # Converter molec/cm² para molec/m²
        column_molec_m2 = column_molec_cm2 * 1e4
        
        # Converter para molec/m³ (assumindo distribuição uniforme)
        concentration_molec_m3 = column_molec_m2 / mixing_height_m
        
        # Converter para mol/m³
        concentration_mol_m3 = concentration_molec_m3 / self.AVOGADRO
        
        # Converter para g/m³
        concentration_g_m3 = concentration_mol_m3 * self.MOLAR_MASS_O3
        
        # Converter para μg/m³
        concentration_ug_m3 = concentration_g_m3 * 1e6
        
        return concentration_ug_m3
    
    def extract_o3_timeseries(
        self,
        lat: float,
        lon: float,
        start_datetime: datetime,
        end_datetime: datetime
    ) -> pd.DataFrame:
        """
        Extrai série temporal de O₃ para uma localização
        
        Args:
            lat: Latitude
            lon: Longitude
            start_datetime: Data/hora inicial (UTC, timezone-naive)
            end_datetime: Data/hora final (UTC, timezone-naive)
        
        Returns:
            DataFrame com colunas: timestamp (timezone-naive UTC), value (μg/m³)
        """
        print(f"🛰️  Extraindo O₃ TEMPO NRT...")
        print(f"   Período: {start_datetime} a {end_datetime}")
        print(f"   Localização: ({lat}, {lon})")
        
        # Buscar granules
        granules = self._search_granules(start_datetime, end_datetime)
        print(f"   Encontrados: {len(granules)} granules")
        
        if len(granules) == 0:
            print(f"   ⚠️  Nenhum granule encontrado")
            return pd.DataFrame(columns=['timestamp', 'value'])
        
        # Extrair dados de cada granule
        data_points = []
        
        for i, granule in enumerate(granules):
            result = self._extract_value_from_granule(granule, lat, lon)
            if result:
                timestamp, value = result
                data_points.append({
                    'timestamp': timestamp,
                    'value': value
                })
        
        if len(data_points) == 0:
            print(f"   ⚠️  Nenhum dado válido extraído")
            return pd.DataFrame(columns=['timestamp', 'value'])
        
        # Criar DataFrame
        df = pd.DataFrame(data_points)
        df = df.sort_values('timestamp').reset_index(drop=True)
        
        print(f"   ✅ Extraídos {len(df)} pontos de dados")
        
        return df


# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    # Credenciais NASA
    NASA_USERNAME = "RSON"
    NASA_PASSWORD = "aHag7EbfcN4rpng."
    
    # Los Angeles
    LAT = 34.0522
    LON = -118.2437
    
    # Testar extração das últimas 3 horas
    extractor = TEMPOO3Extractor(NASA_USERNAME, NASA_PASSWORD)
    
    end_datetime = datetime.utcnow()
    start_datetime = end_datetime - timedelta(hours=3)
    
    df = extractor.extract_o3_timeseries(
        lat=LAT,
        lon=LON,
        start_datetime=start_datetime,
        end_datetime=end_datetime
    )
    
    print("\n" + "="*80)
    print("RESULTADO:")
    print("="*80)
    print(df)
    
    if len(df) > 0:
        print(f"\nÚltimo valor: {df.iloc[-1]['value']:.2f} μg/m³")
        print(f"Timestamp: {df.iloc[-1]['timestamp']}")
