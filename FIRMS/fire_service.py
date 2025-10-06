"""
Módulo de Serviços de Incêndios
Fornece dados de incêndios florestais em uma região usando FIRMS NASA
"""

import requests
from datetime import datetime
from typing import Dict, Any, List
import math


def get_fires_in_region(
    latitude: float, longitude: float, radius_km: float = 300.0, map_key: str = None, sensor: str = "VIIRS_SNPP_NRT"
) -> Dict[str, Any]:
    """
    Retorna dados de incêndios reais na região usando a API FIRMS (MODIS / VIIRS).

    Args:
        latitude: Latitude do centro da busca (decimal graus)
        longitude: Longitude do centro da busca (decimal graus)
        radius_km: Raio de busca em quilômetros (padrão: 300 km)
        map_key: Chave de API exigida pela FIRMS (MAP_KEY)
        sensor: Sensor/dataset da FIRMS (ex: "VIIRS_SNPP_NRT", "MODIS_NRT", etc.)

    Returns:
        Dict com dados de incêndios reais na região
    """
    map_key = map_key or "6ad800a0f84270bdcf02c84efc0e542d"

    # FIRMS oferece endpoint “area” para obter hotspots dentro de uma caixa (bounding box),
    # mas não exatamente por raio circular. Vamos converter o círculo em uma bbox simples:
    # Aproximações simples: 1° ≈ 111 km em latitude
    lat_delta = radius_km / 111.0
    # para longitude, corrigir pela latitude
    lon_delta = radius_km / (111.0 * math.cos(math.radians(latitude)))

    min_lat = latitude - lat_delta
    max_lat = latitude + lat_delta
    min_lon = longitude - lon_delta
    max_lon = longitude + lon_delta

    # Construir URL da API. Exemplo baseado na documentação do FIRMS:
    # https://firms.modaps.eosdis.nasa.gov/api/
    # O endpoint “area” (ou similar) permite filtro por bbox, sensor e data.
    url = (
        f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/"
        f"{map_key}/{sensor}"
        f"?xmin={min_lon}&xmax={max_lon}&ymin={min_lat}&ymax={max_lat}"
        # opcionalmente filtre por datas
        # f"&start={start_date}&end={end_date}"
    )

    resp = requests.get(url)
    if resp.status_code != 200:
        raise RuntimeError(f"Erro ao obter dados da API FIRMS: {resp.status_code}: {resp.text}")

    # A resposta CSV contém colunas como latitude, longitude, brightness, confidence, etc.
    text = resp.text

    # Converter CSV em lista de dicionários.
    # Simples abordagem:
    lines = text.splitlines()
    header = lines[0].split(",")
    fires: List[Dict[str, Any]] = []
    for line in lines[1:]:
        parts = line.split(",")
        if len(parts) != len(header):
            continue
        rec = dict(zip(header, parts))
        # Converter tipos apropriados
        rec["latitude"] = float(rec["latitude"])
        rec["longitude"] = float(rec["longitude"])
        # Se houver campo “frp” ou “brightness” ou “radiative_power”, mantê-lo
        if "frp" in rec:
            rec["frp_mw"] = float(rec["frp"])
        # converter confiança
        if "confidence" in rec:
            rec["confidence"] = float(rec["confidence"])
        # calcular distância real do centro
        # usar fórmula simples de haversine ou aproximação:
        # aqui uso aproximação plana (válido para distâncias pequenas):
        dlat = rec["latitude"] - latitude
        dlon = rec["longitude"] - longitude
        # converter para km
        rec["distance_km"] = math.sqrt((dlat * 111.0) ** 2 + (dlon * 111.0 * math.cos(math.radians(latitude))) ** 2)
        fires.append(rec)

    num_fires = len(fires)

    # Agora você pode manter a lógica de agregação que tinha, adaptando para os campos reais:
    # Exemplo simplificado:
    total_frp = sum(f.get("frp_mw", 0.0) for f in fires)

    # Definir categorias de intensidade com base em frp_mw (ou outro campo real)
    def classify_intensity(frp: float):
        if frp < 50:
            return "Low"
        elif frp < 150:
            return "Moderate"
        elif frp < 300:
            return "High"
        else:
            return "Very High"

    for f in fires:
        f["intensity"] = classify_intensity(f.get("frp_mw", 0.0))

    intensity_stats = {
        "low": sum(1 for f in fires if f["intensity"] == "Low"),
        "moderate": sum(1 for f in fires if f["intensity"] == "Moderate"),
        "high": sum(1 for f in fires if f["intensity"] == "High"),
        "very_high": sum(1 for f in fires if f["intensity"] == "Very High"),
    }

    # Definir risco regional com base no número de focos (você pode refinar isso)
    if num_fires == 0:
        regional_risk = "No Risk"
        recommended_action = "Normal activities"
        risk_color = "green"
    elif num_fires <= 3:
        regional_risk = "Low Risk"
        recommended_action = "Monitor conditions"
        risk_color = "yellow"
    elif num_fires <= 8:
        regional_risk = "Moderate Risk"
        recommended_action = "Be cautious, avoid outdoor smoke exposures"
        risk_color = "orange"
    else:
        regional_risk = "High Risk"
        recommended_action = "Limit outdoor activities, monitor air quality closely"
        risk_color = "red"

    return {
        "search_parameters": {
            "center_latitude": latitude,
            "center_longitude": longitude,
            "radius_km": radius_km,
            "bbox": (min_lat, min_lon, max_lat, max_lon),
            "sensor": sensor,
        },
        "summary": {
            "total_fires": num_fires,
            "regional_risk": regional_risk,
            "total_frp_mw": round(total_frp, 1),
            "intensity_distribution": intensity_stats,
            "recommended_action": recommended_action,
            "risk_color": risk_color,
        },
        "fires": fires,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "source": "NASA FIRMS",
    }


# exemplo_fires.py
from pprint import pprint

# suponha que a função já esteja definida ou importada:
# from fires import get_fires_in_region

# Coordenadas aproximadas de Brasília (Brasil)
latitude = -15.793889
longitude = -47.882778

# Chave da API FIRMS (você precisa usar a sua própria)

# Chamada da função
try:
    resultado = get_fires_in_region(
        latitude=latitude,
        longitude=longitude,
        radius_km=300.0,  # busca em raio de 300 km
        sensor="VIIRS_SNPP_NRT",  # pode trocar por MODIS_NRT, VIIRS_NOAA20_NRT, etc.
    )

    # Exibir o resumo geral
    print("\n===== RESUMO REGIONAL =====")
    pprint(resultado["summary"])

    # Exibir os 3 primeiros focos detectados
    print("\n===== PRIMEIROS FOCOS DETECTADOS =====")
    for fire in resultado["fires"][:3]:
        print(
            f"- Lat: {fire['latitude']:.3f}, Lon: {fire['longitude']:.3f}, "
            f"FRP: {fire.get('frp_mw', 'N/A')} MW, Confiança: {fire.get('confidence', 'N/A')}%, "
            f"Distância: {fire['distance_km']:.1f} km"
        )

except Exception as e:
    print("Erro:", e)
