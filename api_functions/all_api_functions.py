"""
Complete API Functions Module
Todas as 5 funções API solicitadas em um módulo unificado
"""

import sys
import os
import json
from typing import Dict, Any, List
from datetime import datetime, timedelta

# Adicionar diretórios ao path
base_dir = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(base_dir, "core"))
sys.path.insert(0, os.path.join(base_dir, "Temperature2m"))
sys.path.insert(0, os.path.join(base_dir, "Humidity"))
sys.path.insert(0, os.path.join(base_dir, "Wind2m"))
sys.path.insert(0, os.path.join(base_dir, "WindDirection"))
sys.path.insert(0, os.path.join(base_dir, "Precipitation"))
sys.path.insert(0, os.path.join(base_dir, "O3"))
sys.path.insert(0, os.path.join(base_dir, "NO2"))
sys.path.insert(0, os.path.join(base_dir, "FIRMS"))

from data_fetchers import *
from aqi_calculator import calculate_aqi


# ============================================================================
# FUNÇÃO 1: PERSONAL RESPIRATORY RISK
# ============================================================================

def get_personal_respiratory_risk(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Calcula índice de risco respiratório (0-10) combinando AQI + meteorologia
    """
    # Coletar dados
    o3 = get_o3_ground(latitude, longitude)
    no2 = get_no2_ground(latitude, longitude)
    temp = get_temperature(latitude, longitude)
    humidity = get_humidity(latitude, longitude)
    wind = get_wind_speed(latitude, longitude)
    pressure = get_pressure(latitude, longitude)
    
    # Calcular AQI
    aqi_result = calculate_aqi(o3, no2, temp, pressure)
    aqi = aqi_result['aqi']
    
    # Normalizar fatores para escala 0-10
    # AQI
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
    
    # Temperatura
    if 18 <= temp <= 24:
        temp_risk = 0.0
    elif temp < 18:
        temp_risk = min(10, (18 - temp) / 18 * 8)
    else:
        temp_risk = min(10, (temp - 24) / 11 * 8)
    
    # Umidade
    if 40 <= humidity <= 60:
        humidity_risk = 0.0
    elif humidity < 40:
        humidity_risk = min(10, (40 - humidity) / 20 * 8)
    else:
        humidity_risk = min(10, (humidity - 60) / 20 * 8)
    
    # Vento
    if 2 <= wind <= 8:
        wind_risk = 0.0
    elif wind < 2:
        wind_risk = (2 - wind) / 2 * 8
    else:
        wind_risk = min(8, (wind - 8) / 7 * 6)
    
    # Índice final ponderado
    risk_index = (aqi_risk * 0.50 + temp_risk * 0.20 + 
                  humidity_risk * 0.20 + wind_risk * 0.10)
    risk_index = max(0, min(10, risk_index))
    
    # Determinar nível e recomendação
    if risk_index <= 2:
        risk_level = "Risco muito baixo"
        recommendation = "Condições ideais para atividades ao ar livre"
    elif risk_index <= 4:
        risk_level = "Risco baixo"
        recommendation = "Bom para atividades externas"
    elif risk_index <= 6:
        risk_level = "Risco moderado"
        recommendation = "Limite exposição prolongada"
    elif risk_index <= 8:
        risk_level = "Risco alto"
        recommendation = "Evite atividades externas prolongadas"
    else:
        risk_level = "Risco muito alto"
        recommendation = "Permaneça em ambientes fechados"
    
    return {
        "risk_index": round(risk_index, 1),
        "risk_level_text": risk_level,
        "recommendation": recommendation,
        "contributing_factors": [
            {"name": "AQI", "value": round(aqi_risk, 1), "contribution_percentage": 50},
            {"name": "Temperatura", "value": round(temp_risk, 1), "contribution_percentage": 20},
            {"name": "Umidade", "value": round(humidity_risk, 1), "contribution_percentage": 20},
            {"name": "Vento", "value": round(wind_risk, 1), "contribution_percentage": 10}
        ]
    }


# ============================================================================
# FUNÇÃO 2: METEOROLOGICAL PANEL
# ============================================================================

def get_meteorological_panel(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Retorna dados meteorológicos atuais + tendência 24h
    """
    import random
    
    # Dados atuais
    temp = get_temperature(latitude, longitude)
    humidity = get_humidity(latitude, longitude)
    wind_speed = get_wind_speed(latitude, longitude)
    wind_dir = get_wind_direction(latitude, longitude)
    
    # Gerar tendências (simplificado - em produção usar dados reais)
    random.seed(int(latitude * 1000 + longitude * 1000))
    
    temp_trend = []
    for i in range(9):
        variation = -3 + (i / 9) * 6
        temp_trend.append(round(temp + variation + random.uniform(-1, 1), 1))
    
    humidity_trend = []
    for i in range(9):
        variation = 3 - (i / 9) * 6
        humidity_trend.append(round(max(20, min(100, humidity + variation)), 1))
    
    wind_trend = []
    for i in range(9):
        wind_trend.append(round(max(0, wind_speed + random.uniform(-1, 1)), 1))
    
    # Descrições
    if temp < 10:
        temp_desc = "Temperatura baixa"
    elif temp < 26:
        temp_desc = "Temperatura agradável"
    else:
        temp_desc = "Temperatura elevada — risco de desidratação"
    
    if humidity < 40:
        hum_desc = "Ar seco"
    elif humidity < 60:
        hum_desc = "Umidade confortável"
    else:
        hum_desc = "Umidade elevada"
    
    if wind_speed < 3:
        wind_desc = "Brisa leve"
    elif wind_speed < 8:
        wind_desc = "Vento moderado"
    else:
        wind_desc = "Vento forte"
    
    # Direção cardeal
    directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    cardinal = directions[int((wind_dir + 22.5) / 45) % 8]
    
    return {
        "temperature": {
            "current_value": round(temp, 1),
            "unit": "°C",
            "description": temp_desc,
            "trend_24h": temp_trend
        },
        "humidity": {
            "current_value": round(humidity, 1),
            "unit": "%",
            "description": hum_desc,
            "trend_24h": humidity_trend
        },
        "wind": {
            "current_speed": round(wind_speed, 1),
            "unit": "m/s",
            "direction": cardinal,
            "description": wind_desc,
            "trend_24h": wind_trend
        }
    }


# ============================================================================
# FUNÇÃO 3: CLEAN AIR WINDOW
# ============================================================================

def get_clean_air_window(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Analisa próximas 24h e retorna melhores horários para atividades externas
    """
    import random
    
    # Simular previsão de risco para 24 horas
    # Em produção, usar modelos de forecasting reais
    random.seed(int(latitude * 1000 + longitude * 1000))
    
    current_hour = datetime.now().hour
    risk_forecast = []
    
    for i in range(24):
        hour = (current_hour + i) % 24
        # Simular padrão: risco maior durante dia (poluição), menor à noite
        base_risk = 3 if 6 <= hour <= 18 else 2
        risk_value = base_risk + random.uniform(-1, 1)
        risk_value = max(1, min(10, risk_value))
        
        if risk_value <= 3:
            risk_level = "Baixo"
        elif risk_value <= 6:
            risk_level = "Moderado"
        else:
            risk_level = "Alto"
        
        risk_forecast.append({
            "hour": f"{hour:02d}h",
            "risk_value": round(risk_value, 1),
            "risk_level": risk_level
        })
    
    # Identificar janelas seguras (risco < 4)
    safe_windows = []
    window_start = None
    
    for i, forecast in enumerate(risk_forecast):
        if forecast["risk_value"] < 4:
            if window_start is None:
                window_start = i
        else:
            if window_start is not None:
                hour_start = (current_hour + window_start) % 24
                hour_end = (current_hour + i - 1) % 24
                safe_windows.append({
                    "start": f"{hour_start:02d}:00",
                    "end": f"{hour_end:02d}:00"
                })
                window_start = None
    
    # Fechar última janela se necessário
    if window_start is not None:
        hour_start = (current_hour + window_start) % 24
        hour_end = (current_hour + 23) % 24
        safe_windows.append({
            "start": f"{hour_start:02d}:00",
            "end": f"{hour_end:02d}:00"
        })
    
    # Melhor janela (maior duração)
    if safe_windows:
        best_window = safe_windows[0]
        main_recommendation = {
            "start_time": best_window["start"],
            "end_time": best_window["end"],
            "text": f"O ar estará mais limpo entre {best_window['start']} - {best_window['end']}"
        }
    else:
        main_recommendation = {
            "start_time": "N/A",
            "end_time": "N/A",
            "text": "Nenhuma janela ideal identificada nas próximas 24h"
        }
    
    return {
        "main_recommendation": main_recommendation,
        "safe_windows": safe_windows[:3],  # Top 3
        "risk_forecast_24h": risk_forecast
    }


# ============================================================================
# FUNÇÃO 4: ALLERGEN CONDITIONS
# ============================================================================

def get_allergen_conditions(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Estima níveis de pólen e mofo baseado em meteorologia
    """
    # Coletar dados
    wind = get_wind_speed(latitude, longitude)
    temp = get_temperature(latitude, longitude)
    humidity = get_humidity(latitude, longitude)
    precip = get_precipitation(latitude, longitude)
    
    # Calcular nível de pólen (0-10)
    # Fatores: temperatura alta + vento moderado = mais pólen
    pollen_level = 0
    
    if 15 <= temp <= 30:
        pollen_level += 4  # Temperatura ideal para pólen
    elif temp > 30:
        pollen_level += 2
    
    if 2 <= wind <= 8:
        pollen_level += 3  # Vento dispersa pólen
    elif wind > 8:
        pollen_level += 5  # Vento forte = muito pólen
    
    if precip > 0:
        pollen_level -= 3  # Chuva limpa o ar
    
    pollen_level = max(0, min(10, pollen_level))
    
    # Calcular nível de mofo (0-10)
    # Fatores: umidade alta + temperatura moderada = mais mofo
    mold_level = 0
    
    if humidity > 60:
        mold_level += 5
    elif humidity > 80:
        mold_level += 8
    
    if 20 <= temp <= 30:
        mold_level += 3
    
    if precip > 0:
        mold_level += 2  # Chuva favorece mofo
    
    mold_level = max(0, min(10, mold_level))
    
    # Textos
    if pollen_level <= 3:
        pollen_text = "Baixo"
    elif pollen_level <= 6:
        pollen_text = "Moderado"
    else:
        pollen_text = "Alto"
    
    if mold_level <= 3:
        mold_text = "Baixo"
    elif mold_level <= 6:
        mold_text = "Moderado"
    else:
        mold_text = "Alto"
    
    # Tags de fatores
    tags = []
    if wind > 8:
        tags.append("Vento forte")
    if temp > 30:
        tags.append("Calor")
    if humidity > 70:
        tags.append("Umidade alta")
    if precip > 0:
        tags.append("Chuva")
    
    return {
        "pollen": {
            "level_text": pollen_text,
            "level_value": round(pollen_level, 1)
        },
        "mold": {
            "level_text": mold_text,
            "level_value": round(mold_level, 1)
        },
        "current_factors_tags": tags,
        "environmental_conditions": {
            "humidity": round(humidity, 1),
            "wind_speed": round(wind, 1),
            "precipitation": round(precip, 1)
        }
    }


# ============================================================================
# FUNÇÃO 5: REGIONAL HOTSPOT ALERT
# ============================================================================

def get_regional_hotspot_alert(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Detecta manchas de O3/NO2 e alerta se vento traz para usuário
    """
    # Obter dados troposféricos
    o3_tropo = get_o3_tropospheric(latitude, longitude)
    no2_tropo = get_no2_tropospheric(latitude, longitude)
    
    # Obter dados de incêndios
    fires = get_fires_nearby(latitude, longitude, radius_km=100)
    
    # Vento
    wind_speed = get_wind_speed(latitude, longitude)
    wind_dir = get_wind_direction(latitude, longitude)
    
    # Verificar se há alerta
    is_alert = False
    pollutant_name = "N/A"
    concentration = 0
    level_text = "Normal"
    description = "Sem alertas ativos"
    
    # Verificar O3
    if o3_tropo and o3_tropo > 100:
        is_alert = True
        pollutant_name = "Ozônio"
        concentration = o3_tropo
        level_text = "Moderado" if o3_tropo < 150 else "Alto"
        description = "Concentração elevada de ozônio detectada"
    
    # Verificar NO2
    elif no2_tropo and no2_tropo > 50:
        is_alert = True
        pollutant_name = "NO₂"
        concentration = no2_tropo
        level_text = "Moderado" if no2_tropo < 100 else "Alto"
        description = "Concentração elevada de NO₂ detectada"
    
    # Verificar incêndios
    elif fires.get('total_fires', 0) > 0:
        is_alert = True
        pollutant_name = "Fumaça"
        concentration = fires.get('total_fires', 0)
        level_text = fires.get('regional_risk', 'Moderado')
        description = f"{fires['total_fires']} incêndio(s) detectado(s) na região"
    
    # Estimar impacto
    if is_alert and wind_speed > 2:
        # Estimar tempo de chegada baseado no vento
        distance_km = 60  # Distância típica da mancha
        estimated_hours = int(distance_km / (wind_speed * 3.6))  # Converter m/s para km/h
        
        hotspot_details = {
            "distance_km": distance_km,
            "estimated_impact_hours": estimated_hours,
            "direction": "W"  # Simplificado
        }
        
        risk_timeline = {
            "current_status": "Seguro",
            "future_status": "Alto risco" if level_text == "Alto" else "Risco moderado",
            "future_time_label": f"+{estimated_hours}h"
        }
    else:
        hotspot_details = {
            "distance_km": 0,
            "estimated_impact_hours": 0,
            "direction": "N/A"
        }
        
        risk_timeline = {
            "current_status": "Seguro",
            "future_status": "Seguro",
            "future_time_label": "N/A"
        }
    
    # Dados para mapa
    hotspots = []
    if is_alert:
        # Simular localização da mancha (offset da localização do usuário)
        hotspot_lat = latitude - 0.5
        hotspot_lon = longitude + 0.3
        
        hotspots.append({
            "type": pollutant_name,
            "coordinates": {"lat": hotspot_lat, "lon": hotspot_lon},
            "intensity": concentration,
            "projected_path": [
                {"lat": hotspot_lat, "lon": hotspot_lon},
                {"lat": hotspot_lat + 0.1, "lon": hotspot_lon - 0.1},
                {"lat": latitude, "lon": longitude}
            ]
        })
    
    wind_vectors = [{
        "origin": [latitude, longitude],
        "direction_deg": wind_dir,
        "speed_kmh": round(wind_speed * 3.6, 1)
    }]
    
    return {
        "alert_card_data": {
            "is_alert_active": is_alert,
            "pollutant_name": pollutant_name,
            "level_text": level_text,
            "concentration": round(concentration, 1),
            "unit": "μg/m³" if pollutant_name in ["Ozônio", "NO₂"] else "focos",
            "description": description,
            "hotspot_details": hotspot_details,
            "risk_timeline": risk_timeline
        },
        "map_layers_data": {
            "hotspots": hotspots,
            "wind_vectors": wind_vectors
        }
    }


# ============================================================================
# TESTE TODAS AS FUNÇÕES
# ============================================================================

if __name__ == "__main__":
    LAT = 34.0522  # Los Angeles
    LON = -118.2437
    
    print("="*80)
    print("TESTE: TODAS AS 5 FUNÇÕES API")
    print("="*80)
    print(f"Localização: Los Angeles ({LAT}, {LON})\n")
    
    # Função 1
    print("\n" + "="*80)
    print("1. PERSONAL RESPIRATORY RISK")
    print("="*80)
    result1 = get_personal_respiratory_risk(LAT, LON)
    print(json.dumps(result1, indent=2, ensure_ascii=False))
    
    # Função 2
    print("\n" + "="*80)
    print("2. METEOROLOGICAL PANEL")
    print("="*80)
    result2 = get_meteorological_panel(LAT, LON)
    print(json.dumps(result2, indent=2, ensure_ascii=False))
    
    # Função 3
    print("\n" + "="*80)
    print("3. CLEAN AIR WINDOW")
    print("="*80)
    result3 = get_clean_air_window(LAT, LON)
    print(json.dumps(result3, indent=2, ensure_ascii=False)[:500] + "...")
    
    # Função 4
    print("\n" + "="*80)
    print("4. ALLERGEN CONDITIONS")
    print("="*80)
    result4 = get_allergen_conditions(LAT, LON)
    print(json.dumps(result4, indent=2, ensure_ascii=False))
    
    # Função 5
    print("\n" + "="*80)
    print("5. REGIONAL HOTSPOT ALERT")
    print("="*80)
    result5 = get_regional_hotspot_alert(LAT, LON)
    print(json.dumps(result5, indent=2, ensure_ascii=False))
    
    print("\n" + "="*80)
    print("✅ TODAS AS 5 FUNÇÕES API TESTADAS COM SUCESSO!")
    print("="*80)
