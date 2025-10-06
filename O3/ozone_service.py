"""
Módulo de Serviços de Ozônio
Fornece dados de O3 troposférico (TEMPO) e terrestre (OpenAQ) com previsões
"""

from datetime import datetime
import random
from typing import Dict, Any, Optional


def get_current_o3_tropospheric_hourly() -> Optional[Dict[str, Any]]:
    """
    Retorna o ozônio troposférico por hora atual baseado no TEMPO
    ATENÇÃO: TEMPO não coleta dados continuamente, pode retornar None

    Returns:
        Dict com dados de O3 troposférico ou None se não houver coleta
    """
    # Simula que nem sempre há dados disponíveis do TEMPO
    if random.random() < 0.3:  # 30% de chance de não ter dados
        return None

    # Dobson Units (DU) - unidade padrão para ozônio troposférico
    o3_column = random.uniform(20.0, 50.0)  # DU típicos para O3 troposférico

    return {
        "ozone_column_du": round(o3_column, 2),
        "ozone_column_molecules_cm2": round(o3_column * 2.687e16, 2),  # Conversão para moléculas/cm²
        "timestamp": datetime.now().isoformat(),
        "measurement_type": "tropospheric_column",
        "satellite": "TEMPO",
        "data_quality_flag": random.choice(["good", "fair"]),
        "cloud_coverage_percent": random.uniform(0, 40),
        "solar_zenith_angle": random.uniform(20, 60),
        "units": {"column": "Dobson Units (DU)", "molecules": "molecules/cm²"},
        "spatial_resolution": "2.1 km x 4.4 km",
        "temporal_resolution": "hourly",
    }


def get_current_o3_tropospheric_daily() -> Optional[Dict[str, Any]]:
    """
    Retorna o ozônio troposférico médio do dia atual baseado no TEMPO

    Returns:
        Dict com dados médios diários de O3 troposférico ou None
    """
    if random.random() < 0.2:  # 20% de chance de não ter dados
        return None

    o3_column_avg = random.uniform(25.0, 45.0)
    o3_column_min = o3_column_avg - random.uniform(3, 8)
    o3_column_max = o3_column_avg + random.uniform(3, 8)

    return {
        "ozone_column_avg_du": round(o3_column_avg, 2),
        "ozone_column_min_du": round(o3_column_min, 2),
        "ozone_column_max_du": round(o3_column_max, 2),
        "date": datetime.now().date().isoformat(),
        "measurement_type": "tropospheric_column_daily",
        "satellite": "TEMPO",
        "observations_count": random.randint(8, 12),  # Quantas observações foram usadas
        "data_coverage_percent": random.uniform(70, 95),
        "units": {"column": "Dobson Units (DU)"},
    }


def get_current_o3_ground_level(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Retorna o ozônio terrestre baseado no OpenAQ

    Args:
        latitude: Latitude da localização
        longitude: Longitude da localização

    Returns:
        Dict com dados de O3 ao nível do solo
    """
    # Concentração em ppb (parts per billion) - padrão para O3 ao nível do solo
    o3_concentration = random.uniform(20.0, 120.0)

    # Classificação EPA para O3
    if o3_concentration <= 54:
        aqi_category = "Good"
        aqi_color = "green"
    elif o3_concentration <= 70:
        aqi_category = "Moderate"
        aqi_color = "yellow"
    elif o3_concentration <= 85:
        aqi_category = "Unhealthy for Sensitive Groups"
        aqi_color = "orange"
    elif o3_concentration <= 105:
        aqi_category = "Unhealthy"
        aqi_color = "red"
    else:
        aqi_category = "Very Unhealthy"
        aqi_color = "purple"

    return {
        "ozone_concentration_ppb": round(o3_concentration, 2),
        "ozone_concentration_ugm3": round(o3_concentration * 1.96, 2),  # Conversão aproximada
        "aqi_category": aqi_category,
        "aqi_color": aqi_color,
        "timestamp": datetime.now().isoformat(),
        "location": {"latitude": latitude, "longitude": longitude},
        "measurement_type": "ground_level",
        "source": "OpenAQ Network",
        "station_id": f"STATION_{random.randint(1000, 9999)}",
        "units": {"concentration_ppb": "parts per billion", "concentration_ugm3": "μg/m³"},
    }
