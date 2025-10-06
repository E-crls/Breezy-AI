import requests
from datetime import datetime, timedelta, timezone
from typing import Dict, Any


def get_current_humidity(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Retorna a umidade relativa (RH2M) mais recente disponível (diário) para as coordenadas informadas,
    usando a API NASA POWER.
    """
    # Intervalo: últimos 7 dias até hoje (UTC)
    today = datetime.now(timezone.utc).date()
    start_date = (today - timedelta(days=7)).strftime("%Y%m%d")
    end_date = today.strftime("%Y%m%d")

    endpoint = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "parameters": "RH2M",
        "community": "AG",  # pode ser "RE" ou "SB" dependendo do caso
        "format": "JSON",
        "start": start_date,
        "end": end_date,
    }
    headers = {
        # Um User-Agent explícito ajuda em alguns proxies/firewalls
        "User-Agent": "humidity-service/1.0 (contact: you@example.com)"
    }

    resp = requests.get(endpoint, params=params, headers=headers, timeout=20)
    try:
        resp.raise_for_status()
    except requests.HTTPError as e:
        # Tenta extrair mensagem útil do corpo
        try:
            err_json = resp.json()
            msg = err_json.get("messages") or err_json.get("error") or err_json
        except Exception:
            msg = resp.text[:300]
        raise RuntimeError(f"Falha na chamada NASA POWER {resp.status_code}: {msg}") from e

    data = resp.json()

    # Mensagens de aviso/erro da API vêm em "messages"
    if isinstance(data, dict) and data.get("messages"):
        # a API pode retornar avisos; não necessariamente são erros
        msgs = " | ".join(map(str, data["messages"]))
        # opcional: logar msgs

    # Extrai o dicionário de RH2M (datas → valores)
    try:
        rh2m_dict = data["properties"]["parameter"]["RH2M"]
        # Seleciona a data mais recente com valor não nulo
        valid_items = [(d, v) for d, v in rh2m_dict.items() if v is not None]
        if not valid_items:
            raise KeyError("Sem valores de RH2M no período solicitado.")
        latest_date, humidity_percent = max(valid_items, key=lambda x: x[0])
    except Exception as e:
        raise RuntimeError(f"Falha ao extrair RH2M da resposta: {e}")

    # Classificação de conforto (mesma regra do seu código original)
    if humidity_percent < 30:
        comfort_level = "Very Dry"
        health_impact = "May cause dry skin and respiratory irritation"
        color = "red"
    elif humidity_percent < 40:
        comfort_level = "Dry"
        health_impact = "May cause mild discomfort for sensitive individuals"
        color = "orange"
    elif humidity_percent <= 60:
        comfort_level = "Comfortable"
        health_impact = "Optimal for most people"
        color = "green"
    elif humidity_percent <= 70:
        comfort_level = "Slightly Humid"
        health_impact = "May feel a bit sticky"
        color = "yellow"
    elif humidity_percent <= 80:
        comfort_level = "Humid"
        health_impact = "May cause discomfort and increase perceived temperature"
        color = "orange"
    else:
        comfort_level = "Very Humid"
        health_impact = "May exacerbate respiratory conditions and feel oppressive"
        color = "red"

    return {
        "relative_humidity_percent": round(float(humidity_percent), 1),
        "comfort_level": comfort_level,
        "health_impact": health_impact,
        "comfort_color": color,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "location": {"latitude": latitude, "longitude": longitude},
        "measurement_height": "2 meters",
        "source": "NASA POWER (daily)",
        "data_quality": "daily-average",
        "units": {"humidity": "percent (%)"},
        "respiratory_considerations": {
            "asthma_risk": "high" if humidity_percent > 80 or humidity_percent < 30 else "low",
            "mold_risk": "high" if humidity_percent > 70 else "low",
            "static_electricity": "high" if humidity_percent < 40 else "low",
        },
        "data_date": latest_date,
        "request_window": {"start": start_date, "end": end_date},
    }


# Exemplo de uso
if __name__ == "__main__":
    # localização de los angeles
    lat = 34.052235
    lon = -118.243683
    humidity_data = get_current_humidity(lat, lon)
    print(humidity_data)
