"""
Exemplo de uso dos módulos de serviços para as análises principais
Demonstra como integrar as diferentes fontes de dados para criar insights
"""

import sys
import os

# Adiciona os diretórios dos módulos ao path
sys.path.append(os.path.join(os.path.dirname(__file__), "Temperature2m"))
sys.path.append(os.path.join(os.path.dirname(__file__), "Temperature2m", "forecasting"))
sys.path.append(os.path.join(os.path.dirname(__file__), "O3"))
sys.path.append(os.path.join(os.path.dirname(__file__), "O3", "forecasting"))
sys.path.append(os.path.join(os.path.dirname(__file__), "NO2"))
sys.path.append(os.path.join(os.path.dirname(__file__), "NO2", "forecasting"))
sys.path.append(os.path.join(os.path.dirname(__file__), "Wind2m"))
sys.path.append(os.path.join(os.path.dirname(__file__), "Wind2m", "forecasting"))
sys.path.append(os.path.join(os.path.dirname(__file__), "Humidity"))
sys.path.append(os.path.join(os.path.dirname(__file__), "Humidity", "forecasting"))
sys.path.append(os.path.join(os.path.dirname(__file__), "Precipitation"))
sys.path.append(os.path.join(os.path.dirname(__file__), "Pressure"))
sys.path.append(os.path.join(os.path.dirname(__file__), "FIRMS"))

# Imports dos módulos atuais
from temperature_service import get_current_t2m
from ozone_service import get_current_o3_ground_level, get_current_o3_tropospheric_hourly
from no2_service import get_current_no2_ground_corrected, get_current_no2_tropospheric_hourly
from wind_service import get_current_wind_speed, get_current_wind_direction
from humidity_service import get_current_humidity
from fire_service import get_fires_in_region

# Imports dos módulos de forecasting
from temperature_forecast import get_t2m_forecast_24h
from ozone_forecast import get_o3_ground_forecast_24h
from no2_forecast import get_no2_ground_forecast_24h
from wind_forecast import get_wind_speed_forecast_24h
from humidity_forecast import get_humidity_forecast_24h


def calculate_aqi(o3_ppb: float, no2_ppb: float) -> dict:
    """
    Calcula AQI baseado nas concentrações de O3 e NO2
    Implementação simplificada da fórmula EPA
    """

    def o3_to_aqi(concentration):
        if concentration <= 54:
            return int((50 / 54) * concentration)
        elif concentration <= 70:
            return int(51 + ((100 - 51) / (70 - 54)) * (concentration - 54))
        elif concentration <= 85:
            return int(101 + ((150 - 101) / (85 - 70)) * (concentration - 70))
        elif concentration <= 105:
            return int(151 + ((200 - 151) / (105 - 85)) * (concentration - 85))
        else:
            return int(201 + ((300 - 201) / (200 - 105)) * (concentration - 105))

    def no2_to_aqi(concentration):
        if concentration <= 53:
            return int((50 / 53) * concentration)
        elif concentration <= 100:
            return int(51 + ((100 - 51) / (100 - 53)) * (concentration - 53))
        elif concentration <= 360:
            return int(101 + ((150 - 101) / (360 - 100)) * (concentration - 100))
        elif concentration <= 649:
            return int(151 + ((200 - 151) / (649 - 360)) * (concentration - 360))
        else:
            return int(201 + ((300 - 201) / (1249 - 649)) * (concentration - 649))

    aqi_o3 = o3_to_aqi(o3_ppb)
    aqi_no2 = no2_to_aqi(no2_ppb)

    final_aqi = max(aqi_o3, aqi_no2)

    if final_aqi <= 50:
        category = "Good"
        color = "green"
    elif final_aqi <= 100:
        category = "Moderate"
        color = "yellow"
    elif final_aqi <= 150:
        category = "Unhealthy for Sensitive Groups"
        color = "orange"
    elif final_aqi <= 200:
        category = "Unhealthy"
        color = "red"
    else:
        category = "Very Unhealthy"
        color = "purple"

    return {
        "aqi": final_aqi,
        "category": category,
        "color": color,
        "o3_aqi": aqi_o3,
        "no2_aqi": aqi_no2,
        "dominant_pollutant": "O3" if aqi_o3 > aqi_no2 else "NO2",
    }


def calculate_respiratory_risk_index(lat: float, lon: float) -> dict:
    """
    Calcula o Índice de Risco Respiratório Pessoal (0-10)
    Combina AQI, temperatura, umidade e vento
    """
    # Coleta dados atuais
    o3_data = get_current_o3_ground_level(lat, lon)
    no2_data = get_current_no2_ground_corrected(lat, lon)
    temp_data = get_current_t2m(lat, lon)
    humidity_data = get_current_humidity(lat, lon)
    wind_data = get_current_wind_speed(lat, lon)

    # Calcula AQI
    aqi_info = calculate_aqi(o3_data["ozone_concentration_ppb"], no2_data["no2_concentration_ppb"])

    # Normaliza cada componente para escala 0-10
    # AQI (0-300 -> 0-10)
    aqi_risk = min(10, aqi_info["aqi"] / 30)

    # Temperatura (risk alto em extremos)
    temp_c = temp_data["temperature_celsius"]
    if 18 <= temp_c <= 26:  # Zona de conforto
        temp_risk = 2
    else:
        temp_risk = min(8, abs(temp_c - 22) / 4)

    # Umidade (risk alto em extremos)
    humidity = humidity_data["relative_humidity_percent"]
    if 40 <= humidity <= 60:  # Zona ideal
        humidity_risk = 1
    else:
        if humidity < 30 or humidity > 80:
            humidity_risk = 8
        else:
            humidity_risk = 4

    # Vento (risk aumenta com velocidade - levanta partículas)
    wind_ms = wind_data["wind_speed_ms"]
    wind_risk = min(6, wind_ms / 3)

    # Cálculo ponderado final
    final_risk = aqi_risk * 0.5 + temp_risk * 0.2 + humidity_risk * 0.2 + wind_risk * 0.1

    # Classificação
    if final_risk <= 3:
        risk_level = "Low"
        risk_color = "green"
        recommendation = "Safe for outdoor activities"
    elif final_risk <= 6:
        risk_level = "Moderate"
        risk_color = "yellow"
        recommendation = "Consider limiting prolonged outdoor activities"
    elif final_risk <= 8:
        risk_level = "High"
        risk_color = "orange"
        recommendation = "Limit outdoor activities, especially for sensitive individuals"
    else:
        risk_level = "Very High"
        risk_color = "red"
        recommendation = "Avoid outdoor activities"

    return {
        "respiratory_risk_index": round(final_risk, 1),
        "risk_level": risk_level,
        "risk_color": risk_color,
        "recommendation": recommendation,
        "components": {
            "aqi_risk": round(aqi_risk, 1),
            "temperature_risk": round(temp_risk, 1),
            "humidity_risk": round(humidity_risk, 1),
            "wind_risk": round(wind_risk, 1),
        },
        "aqi_info": aqi_info,
        "environmental_data": {
            "temperature_c": temp_c,
            "humidity_percent": humidity,
            "wind_speed_ms": wind_ms,
            "o3_ppb": o3_data["ozone_concentration_ppb"],
            "no2_ppb": no2_data["no2_concentration_ppb"],
        },
    }


def check_smoke_impact_alert(lat: float, lon: float, radius_km: float = 300) -> dict:
    """
    Verifica alertas de impacto de fumaça
    Correlaciona incêndios com direção do vento
    """
    # Dados de incêndios na região
    fires_data = get_fires_in_region(lat, lon, radius_km)

    # Direção do vento atual e previsão
    wind_dir = get_current_wind_direction(lat, lon)
    wind_forecast = get_wind_speed_forecast_24h(lat, lon)

    # Análise de impacto
    high_risk_fires = [f for f in fires_data["fires"] if f["threat_level"] in ["High", "Very High"]]

    alert_active = False
    smoke_risk = "No Risk"
    impact_timeline = []

    if high_risk_fires:
        # Lógica simplificada de dispersão de fumaça
        # (numa implementação real, seria muito mais complexa)
        for fire in high_risk_fires[:3]:  # Top 3 mais perigosos
            if fire["distance_km"] < 150:  # Fogo próximo
                alert_active = True
                smoke_risk = "High Risk"
                impact_timeline.append(
                    {
                        "fire_id": fire["fire_id"],
                        "estimated_impact_hours": fire["distance_km"] / 20,  # Estimativa simples
                        "intensity": fire["intensity"],
                    }
                )

    return {
        "smoke_alert_active": alert_active,
        "smoke_risk_level": smoke_risk,
        "total_fires_in_region": fires_data["summary"]["total_fires"],
        "high_risk_fires": len(high_risk_fires),
        "impact_timeline": impact_timeline,
        "wind_direction": wind_dir["wind_direction_cardinal"],
        "regional_recommendation": fires_data["summary"]["recommended_action"],
    }


def find_clean_air_windows(lat: float, lon: float) -> dict:
    """
    Encontra as melhores janelas de ar limpo nas próximas 24h
    """
    # Previsões para 24h
    o3_forecast = get_o3_ground_forecast_24h(lat, lon)
    no2_forecast = get_no2_ground_forecast_24h(lat, lon)
    temp_forecast = get_t2m_forecast_24h(lat, lon)
    humidity_forecast = get_humidity_forecast_24h(lat, lon)

    hourly_risks = []

    # Calcula risco para cada hora
    for hour in range(24):
        o3_conc = o3_forecast["forecasts"][hour]["ozone_concentration_ppb"]
        no2_conc = no2_forecast["forecasts"][hour]["no2_concentration_ppb"]
        temp_c = temp_forecast["forecasts"][hour]["temperature_celsius"]
        humidity = humidity_forecast["forecasts"][hour]["relative_humidity_percent"]

        # Cálculo simplificado do risco horário
        aqi_info = calculate_aqi(o3_conc, no2_conc)
        aqi_risk = min(10, aqi_info["aqi"] / 30)

        temp_risk = 2 if 18 <= temp_c <= 26 else min(8, abs(temp_c - 22) / 4)
        humidity_risk = 1 if 40 <= humidity <= 60 else (8 if humidity < 30 or humidity > 80 else 4)

        hourly_risk = aqi_risk * 0.6 + temp_risk * 0.2 + humidity_risk * 0.2

        hourly_risks.append(
            {
                "hour": hour,
                "timestamp": o3_forecast["forecasts"][hour]["timestamp"],
                "risk_score": round(hourly_risk, 1),
                "aqi": aqi_info["aqi"],
            }
        )

    # Encontra as melhores janelas (risk < 4)
    safe_windows = []
    current_window = []

    for hour_data in hourly_risks:
        if hour_data["risk_score"] < 4:
            current_window.append(hour_data)
        else:
            if current_window and len(current_window) >= 2:  # Janela de pelo menos 2h
                safe_windows.append(
                    {
                        "start_hour": current_window[0]["hour"],
                        "end_hour": current_window[-1]["hour"],
                        "duration_hours": len(current_window),
                        "avg_risk": round(sum(h["risk_score"] for h in current_window) / len(current_window), 1),
                        "start_time": current_window[0]["timestamp"],
                        "end_time": current_window[-1]["timestamp"],
                    }
                )
            current_window = []

    # Adiciona última janela se aplicável
    if current_window and len(current_window) >= 2:
        safe_windows.append(
            {
                "start_hour": current_window[0]["hour"],
                "end_hour": current_window[-1]["hour"],
                "duration_hours": len(current_window),
                "avg_risk": round(sum(h["risk_score"] for h in current_window) / len(current_window), 1),
                "start_time": current_window[0]["timestamp"],
                "end_time": current_window[-1]["timestamp"],
            }
        )

    # Encontra a melhor janela
    best_window = None
    if safe_windows:
        best_window = max(safe_windows, key=lambda w: w["duration_hours"])

    return {
        "clean_air_windows": safe_windows,
        "best_window": best_window,
        "total_safe_hours": sum(w["duration_hours"] for w in safe_windows),
        "hourly_forecast": hourly_risks,
    }


# Exemplo de uso
if __name__ == "__main__":
    # Coordenadas de exemplo (Los Angeles, CA)
    lat, lon = 34.0522, -118.2437

    print("=== ANÁLISE COMPLETA DE QUALIDADE DO AR ===\n")

    # 1. AQI atual
    o3_current = get_current_o3_ground_level(lat, lon)
    no2_current = get_current_no2_ground_corrected(lat, lon)
    current_aqi = calculate_aqi(o3_current["ozone_concentration_ppb"], no2_current["no2_concentration_ppb"])

    print(f"1. AQI ATUAL: {current_aqi['aqi']} ({current_aqi['category']})")
    print(f"   Poluente dominante: {current_aqi['dominant_pollutant']}")

    # 2. Índice de Risco Respiratório
    respiratory_risk = calculate_respiratory_risk_index(lat, lon)
    print(
        f"\n2. RISCO RESPIRATÓRIO: {respiratory_risk['respiratory_risk_index']}/10 ({respiratory_risk['risk_level']})"
    )
    print(f"   Recomendação: {respiratory_risk['recommendation']}")

    # 3. Alerta de Fumaça
    smoke_alert = check_smoke_impact_alert(lat, lon)
    print(f"\n3. ALERTA DE FUMAÇA: {'ATIVO' if smoke_alert['smoke_alert_active'] else 'INATIVO'}")
    print(f"   Incêndios na região (300km): {smoke_alert['total_fires_in_region']}")

    # 4. Janelas de Ar Limpo
    clean_windows = find_clean_air_windows(lat, lon)
    print(f"\n4. JANELAS DE AR LIMPO (próximas 24h):")
    if clean_windows["best_window"]:
        best = clean_windows["best_window"]
        print(f"   Melhor janela: {best['duration_hours']}h (das {best['start_hour']}h às {best['end_hour']}h)")
    else:
        print("   Nenhuma janela segura identificada")

    # 5. Dados TEMPO (se disponíveis)
    tempo_o3 = get_current_o3_tropospheric_hourly()
    tempo_no2 = get_current_no2_tropospheric_hourly()

    print(f"\n5. DADOS SATELITAIS (TEMPO):")
    print(f"   O3 troposférico: {'Disponível' if tempo_o3 else 'Não disponível'}")
    print(f"   NO2 troposférico: {'Disponível' if tempo_no2 else 'Não disponível'}")

    print("\n=== ANÁLISE CONCLUÍDA ===")
