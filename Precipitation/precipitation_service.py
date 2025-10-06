import requests
from datetime import datetime, timedelta, timezone


def get_current_precipitation(latitude: float, longitude: float) -> float:
    """
    Retorna o valor numérico da precipitação atual (mm/h) mais recente
    usando dados reais da API NASA POWER (Hourly, PRECTOTCORR).
    Substitui valores -999.0 por 0.0 (sem dados).
    """
    today = datetime.now(timezone.utc).date()
    start_date = (today - timedelta(days=2)).strftime("%Y%m%d")
    end_date = today.strftime("%Y%m%d")

    url = "https://power.larc.nasa.gov/api/temporal/hourly/point"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "parameters": "PRECTOTCORR",  # precipitação corrigida (mm/h)
        "community": "SB",  # Sustainable Buildings tem boa cobertura
        "start": start_date,
        "end": end_date,
        "time-standard": "UTC",
        "format": "JSON",
    }

    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    data = r.json()

    try:
        series = data["properties"]["parameter"]["PRECTOTCORR"]
        # Filtra apenas valores válidos (ignorando None)
        valid = [(ts, v) for ts, v in series.items() if v is not None]
        if not valid:
            raise RuntimeError("Sem valores de PRECTOTCORR disponíveis.")

        # Seleciona a última hora disponível
        latest_ts, precip = max(valid, key=lambda kv: kv[0])

        # Substitui -999.0 por 0.0 (sem dados)
        if precip == -999.0:
            precip = 0.0

        return round(float(precip), 2)

    except Exception as e:
        raise RuntimeError(f"Falha ao extrair PRECTOTCORR: {e}")


if __name__ == "__main__":
    lat, lon = -23.55, -46.63  # São Paulo
    try:
        precip = get_current_precipitation(lat, lon)
        print(f"Precipitação atual: {precip} mm/h")
    except Exception as e:
        print("Erro:", e)
