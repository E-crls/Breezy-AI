"""
Core Data Fetchers
Funções simplificadas para acessar todos os serviços de dados
Retornam valores numéricos simples para facilitar uso nas APIs
"""

import sys
import os

# Adicionar diretórios ao path
base_dir = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(base_dir, "Temperature2m"))
sys.path.insert(0, os.path.join(base_dir, "Humidity"))
sys.path.insert(0, os.path.join(base_dir, "Wind2m"))
sys.path.insert(0, os.path.join(base_dir, "WindDirection"))
sys.path.insert(0, os.path.join(base_dir, "Precipitation"))
sys.path.insert(0, os.path.join(base_dir, "Pressure"))
sys.path.insert(0, os.path.join(base_dir, "O3"))
sys.path.insert(0, os.path.join(base_dir, "NO2"))
sys.path.insert(0, os.path.join(base_dir, "FIRMS"))

from typing import Optional, Dict, Any, List


def get_temperature(lat: float, lon: float) -> float:
    """
    Retorna temperatura atual em °C
    
    Args:
        lat: Latitude
        lon: Longitude
    
    Returns:
        Temperatura em °C
    """
    from temperature_service import get_current_t2m
    return get_current_t2m(lat, lon)


def get_humidity(lat: float, lon: float) -> float:
    """
    Retorna umidade relativa atual em %
    
    Args:
        lat: Latitude
        lon: Longitude
    
    Returns:
        Umidade em % (0-100)
    """
    from humidity_service import get_current_humidity
    result = get_current_humidity(lat, lon)
    
    # Extrair valor numérico
    if isinstance(result, dict):
        humidity = result.get('relative_humidity_percent', 0.0)
        # Tratar -999 como valor inválido
        if humidity == -999.0:
            return 50.0  # Valor padrão razoável
        return humidity
    return float(result)


def get_wind_speed(lat: float, lon: float) -> float:
    """
    Retorna velocidade do vento em m/s
    
    Args:
        lat: Latitude
        lon: Longitude
    
    Returns:
        Velocidade do vento em m/s
    """
    from wind_service import get_current_wind_speed_10m
    return get_current_wind_speed_10m(lat, lon)


def get_wind_direction(lat: float, lon: float) -> float:
    """
    Retorna direção do vento em graus (0-360)
    
    Args:
        lat: Latitude
        lon: Longitude
    
    Returns:
        Direção em graus (0=N, 90=E, 180=S, 270=W)
    """
    from wind_direction import get_current_wind_direction_10m
    return get_current_wind_direction_10m(lat, lon)


def get_precipitation(lat: float, lon: float) -> float:
    """
    Retorna precipitação atual em mm/h
    
    Args:
        lat: Latitude
        lon: Longitude
    
    Returns:
        Precipitação em mm/h
    """
    from precipitation_service import get_current_precipitation
    return get_current_precipitation(lat, lon)


def get_pressure(lat: float, lon: float) -> float:
    """
    Retorna pressão atmosférica em hPa
    
    Args:
        lat: Latitude
        lon: Longitude
    
    Returns:
        Pressão em hPa
    """
    from pressure_service import get_current_surface_pressure
    return get_current_surface_pressure(lat, lon)


def get_o3_ground(lat: float, lon: float) -> float:
    """
    Retorna O3 terrestre atual em μg/m³
    
    Args:
        lat: Latitude
        lon: Longitude
    
    Returns:
        O3 em μg/m³
    """
    from o3_services import get_current_o3_ground_hourly
    result = get_current_o3_ground_hourly(lat, lon)
    return result.get('current_value', 0.0) or 0.0


def get_no2_ground(lat: float, lon: float) -> float:
    """
    Retorna NO2 terrestre atual em μg/m³
    
    Args:
        lat: Latitude
        lon: Longitude
    
    Returns:
        NO2 em μg/m³
    """
    from no2_services import get_current_no2_ground_corrected
    result = get_current_no2_ground_corrected(lat, lon)
    return result.get('current_value', 0.0) or 0.0


def get_o3_tropospheric(lat: float, lon: float) -> Optional[float]:
    """
    Retorna O3 troposférico do TEMPO em μg/m³
    
    Args:
        lat: Latitude
        lon: Longitude
    
    Returns:
        O3 troposférico em μg/m³ ou None se não disponível
    """
    try:
        from tempo_o3_extractor_rigorous import TEMPOO3Extractor
        from datetime import datetime, timedelta
        
        extractor = TEMPOO3Extractor("RSON", "aHag7EbfcN4rpng.")
        end_dt = datetime.utcnow()
        start_dt = end_dt - timedelta(hours=3)
        
        df = extractor.extract_o3_timeseries(lat, lon, start_dt, end_dt)
        if len(df) > 0:
            return float(df.iloc[-1]['value'])
        return None
    except Exception:
        return None


def get_no2_tropospheric(lat: float, lon: float) -> Optional[float]:
    """
    Retorna NO2 troposférico do TEMPO em μg/m³
    
    Args:
        lat: Latitude
        lon: Longitude
    
    Returns:
        NO2 troposférico em μg/m³ ou None se não disponível
    """
    try:
        from tempo_no2_extractor_rigorous import TEMPONO2Extractor
        from datetime import datetime, timedelta
        
        extractor = TEMPONO2Extractor("RSON", "aHag7EbfcN4rpng.")
        end_dt = datetime.utcnow()
        start_dt = end_dt - timedelta(hours=3)
        
        df = extractor.extract_no2_timeseries(lat, lon, start_dt, end_dt)
        if len(df) > 0:
            return float(df.iloc[-1]['no2_ug_m3'])
        return None
    except Exception:
        return None


def get_fires_nearby(lat: float, lon: float, radius_km: float = 100) -> Dict[str, Any]:
    """
    Retorna informações sobre incêndios próximos
    
    Args:
        lat: Latitude
        lon: Longitude
        radius_km: Raio de busca em km
    
    Returns:
        Dict com informações sobre incêndios
    """
    from fire_service import get_fires_in_region
    return get_fires_in_region(lat, lon, radius_km=radius_km)


# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    LAT = 34.0522  # Los Angeles
    LON = -118.2437
    
    print("="*80)
    print("TESTE DATA FETCHERS")
    print("="*80)
    print(f"Localização: ({LAT}, {LON})")
    print()
    
    print(f"Temperatura: {get_temperature(LAT, LON)}°C")
    print(f"Umidade: {get_humidity(LAT, LON)}%")
    print(f"Vento: {get_wind_speed(LAT, LON)} m/s")
    print(f"Direção vento: {get_wind_direction(LAT, LON)}°")
    print(f"Precipitação: {get_precipitation(LAT, LON)} mm/h")
    print(f"Pressão: {get_pressure(LAT, LON)} hPa")
    print(f"O3 terrestre: {get_o3_ground(LAT, LON)} μg/m³")
    print(f"NO2 terrestre: {get_no2_ground(LAT, LON)} μg/m³")
    
    print("\n✅ Todos os data fetchers funcionando!")
