"""
API Function 1: Personal Respiratory Risk Index
Calcula índice de risco respiratório (0-10) combinando AQI + meteorologia
"""

import sys
import os

# Adicionar diretórios ao path
base_dir = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(base_dir, "core"))

from typing import Dict, Any
from data_fetchers import (
    get_temperature,
    get_humidity,
    get_wind_speed,
    get_o3_ground,
    get_no2_ground,
    get_pressure
)
from aqi_calculator import calculate_aqi


def calculate_respiratory_risk_index(
    aqi: float,
    temperature_c: float,
    humidity_percent: float,
    wind_speed_ms: float
) -> Dict[str, Any]:
    """
    Calcula índice de risco respiratório baseado em múltiplos fatores
    
    Ponderação:
    - AQI: 50%
    - Temperatura: 20%
    - Umidade: 20%
    - Vento: 10%
    
    Args:
        aqi: Air Quality Index (0-500)
        temperature_c: Temperatura em °C
        humidity_percent: Umidade relativa em %
        wind_speed_ms: Velocidade do vento em m/s
    
    Returns:
        Dict com índice de risco e fatores contribuintes
    """
    
    # ========================================================================
    # 1. NORMALIZAR AQI PARA ESCALA 0-10
    # ========================================================================
    # AQI 0-50 = Risco 0-2 (Bom)
    # AQI 51-100 = Risco 2-4 (Moderado)
    # AQI 101-150 = Risco 4-6 (Moderado-Alto)
    # AQI 151-200 = Risco 6-8 (Alto)
    # AQI 201+ = Risco 8-10 (Muito Alto)
    
    if aqi <= 50:
        aqi_risk = (aqi / 50) * 2
    elif aqi <= 100:
        aqi_risk = 2 + ((aqi - 50) / 50) * 2
    elif aqi <= 150:
        aqi_risk = 4 + ((aqi - 100) / 50) * 2
    elif aqi <= 200:
        aqi_risk = 6 + ((aqi - 150) / 50) * 2
    else:
        aqi_risk = min(10, 8 + ((aqi - 200) / 100) * 2)
    
    # ========================================================================
    # 2. NORMALIZAR TEMPERATURA PARA ESCALA 0-10
    # ========================================================================
    # Temperatura ideal: 18-24°C = Risco 0-2
    # Frio extremo (<0°C) ou Calor extremo (>35°C) = Risco 8-10
    
    if 18 <= temperature_c <= 24:
        temp_risk = 0.0
    elif temperature_c < 18:
        # Frio aumenta risco
        if temperature_c < 0:
            temp_risk = 10.0
        else:
            temp_risk = (18 - temperature_c) / 18 * 8
    else:
        # Calor aumenta risco
        if temperature_c > 35:
            temp_risk = 10.0
        else:
            temp_risk = (temperature_c - 24) / 11 * 8
    
    # ========================================================================
    # 3. NORMALIZAR UMIDADE PARA ESCALA 0-10
    # ========================================================================
    # Umidade ideal: 40-60% = Risco 0-2
    # Muito seco (<20%) ou muito úmido (>80%) = Risco 8-10
    
    if 40 <= humidity_percent <= 60:
        humidity_risk = 0.0
    elif humidity_percent < 40:
        # Ar seco aumenta risco
        if humidity_percent < 20:
            humidity_risk = 10.0
        else:
            humidity_risk = (40 - humidity_percent) / 20 * 8
    else:
        # Ar úmido aumenta risco
        if humidity_percent > 80:
            humidity_risk = 10.0
        else:
            humidity_risk = (humidity_percent - 60) / 20 * 8
    
    # ========================================================================
    # 4. NORMALIZAR VENTO PARA ESCALA 0-10
    # ========================================================================
    # Vento fraco (<2 m/s) = Risco alto (poluentes acumulam)
    # Vento moderado (2-8 m/s) = Risco baixo (dispersão)
    # Vento forte (>15 m/s) = Risco moderado (irritação)
    
    if 2 <= wind_speed_ms <= 8:
        wind_risk = 0.0  # Ideal para dispersão
    elif wind_speed_ms < 2:
        # Vento fraco = acúmulo de poluentes
        wind_risk = (2 - wind_speed_ms) / 2 * 8
    else:
        # Vento forte = irritação
        if wind_speed_ms > 15:
            wind_risk = 8.0
        else:
            wind_risk = (wind_speed_ms - 8) / 7 * 6
    
    # ========================================================================
    # 5. CALCULAR ÍNDICE FINAL PONDERADO
    # ========================================================================
    risk_index = (
        aqi_risk * 0.50 +        # 50% peso
        temp_risk * 0.20 +       # 20% peso
        humidity_risk * 0.20 +   # 20% peso
        wind_risk * 0.10         # 10% peso
    )
    
    # Limitar entre 0 e 10
    risk_index = max(0, min(10, risk_index))
    
    # ========================================================================
    # 6. DETERMINAR NÍVEL DE RISCO E RECOMENDAÇÃO
    # ========================================================================
    if risk_index <= 2:
        risk_level = "Risco muito baixo"
        recommendation = "Condições ideais para atividades ao ar livre"
    elif risk_index <= 4:
        risk_level = "Risco baixo"
        recommendation = "Bom para atividades externas"
    elif risk_index <= 6:
        risk_level = "Risco moderado"
        recommendation = "Limite exposição prolongada, especialmente grupos sensíveis"
    elif risk_index <= 8:
        risk_level = "Risco alto"
        recommendation = "Evite atividades externas prolongadas"
    else:
        risk_level = "Risco muito alto"
        recommendation = "Permaneça em ambientes fechados, especialmente grupos de risco"
    
    # ========================================================================
    # 7. RETORNAR RESULTADO
    # ========================================================================
    return {
        "risk_index": round(risk_index, 1),
        "risk_level_text": risk_level,
        "recommendation": recommendation,
        "contributing_factors": [
            {
                "name": "AQI",
                "value": round(aqi_risk, 1),
                "contribution_percentage": 50
            },
            {
                "name": "Temperatura",
                "value": round(temp_risk, 1),
                "contribution_percentage": 20
            },
            {
                "name": "Umidade",
                "value": round(humidity_risk, 1),
                "contribution_percentage": 20
            },
            {
                "name": "Vento",
                "value": round(wind_risk, 1),
                "contribution_percentage": 10
            }
        ]
    }


def get_personal_respiratory_risk(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    API Function: Retorna índice de risco respiratório pessoal
    
    Args:
        latitude: Latitude da localização
        longitude: Longitude da localização
    
    Returns:
        Dict com índice de risco, nível, recomendação e fatores contribuintes
    """
    
    print(f"🫁 Calculando risco respiratório para ({latitude}, {longitude})...")
    
    # ========================================================================
    # 1. COLETAR DADOS
    # ========================================================================
    print("   📊 Coletando dados...")
    
    # Qualidade do ar
    o3_ug_m3 = get_o3_ground(latitude, longitude)
    no2_ug_m3 = get_no2_ground(latitude, longitude)
    
    # Meteorologia
    temperature_c = get_temperature(latitude, longitude)
    humidity_percent = get_humidity(latitude, longitude)
    wind_speed_ms = get_wind_speed(latitude, longitude)
    pressure_hpa = get_pressure(latitude, longitude)
    
    print(f"   ✅ O3: {o3_ug_m3:.1f} μg/m³")
    print(f"   ✅ NO2: {no2_ug_m3:.1f} μg/m³")
    print(f"   ✅ Temp: {temperature_c:.1f}°C")
    print(f"   ✅ Umidade: {humidity_percent:.1f}%")
    print(f"   ✅ Vento: {wind_speed_ms:.1f} m/s")
    
    # ========================================================================
    # 2. CALCULAR AQI
    # ========================================================================
    print("   🧮 Calculando AQI...")
    aqi_result = calculate_aqi(o3_ug_m3, no2_ug_m3, temperature_c, pressure_hpa)
    aqi = aqi_result['aqi']
    
    print(f"   ✅ AQI: {aqi} ({aqi_result['category']})")
    
    # ========================================================================
    # 3. CALCULAR RISCO RESPIRATÓRIO
    # ========================================================================
    print("   🫁 Calculando índice de risco...")
    risk_result = calculate_respiratory_risk_index(
        aqi=aqi,
        temperature_c=temperature_c,
        humidity_percent=humidity_percent,
        wind_speed_ms=wind_speed_ms
    )
    
    print(f"   ✅ Risco: {risk_result['risk_index']}/10 ({risk_result['risk_level_text']})")
    
    return risk_result


# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    import json
    
    print("="*80)
    print("TESTE: Personal Respiratory Risk API")
    print("="*80)
    
    # Los Angeles
    LAT = 34.0522
    LON = -118.2437
    
    result = get_personal_respiratory_risk(LAT, LON)
    
    print("\n" + "="*80)
    print("RESULTADO:")
    print("="*80)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    print("\n✅ API Function 1 testada com sucesso!")
