import requests
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional

# ---------------- Helpers ---------------- #


def _power_get(url: str, params: Dict[str, Any]) -> Dict[str, Any]:
    r = requests.get(url, params=params, timeout=30, headers={"User-Agent": "surface-pressure-service/1.1"})
    r.raise_for_status()
    return r.json()


def _latest_valid(series: Dict[str, Any]) -> Optional[float]:
    """
    Recebe um dict {'YYYYMMDDHH' ou 'YYYYMMDD': valor} e retorna o último valor válido.
    Válido = numérico, não None, != -999.0.
    """
    if not series:
        return None
    valid = []
    for ts, v in series.items():
        if v is None:
            continue
        try:
            fv = float(v)
        except Exception:
            continue
        if fv == -999.0:
            continue
        valid.append((ts, fv))
    if not valid:
        return None
    latest_ts, latest_val = max(valid, key=lambda kv: kv[0])
    return latest_val


def _fetch_hourly_ps(lat: float, lon: float, start: str, end: str, community: str) -> Optional[float]:
    url = "https://power.larc.nasa.gov/api/temporal/hourly/point"
    params = {
        "latitude": lat,
        "longitude": lon,
        "parameters": "PS",  # Surface Pressure (kPa) - horário
        "community": community,  # SB -> AG -> RE
        "start": start,
        "end": end,
        "time-standard": "UTC",
        "format": "JSON",
    }
    data = _power_get(url, params)
    series = (data.get("properties") or {}).get("parameter", {}).get("PS")
    if not series:
        return None
    return _latest_valid(series)


def _fetch_daily_ps(lat: float, lon: float, start: str, end: str, community: str) -> Optional[float]:
    url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        "latitude": lat,
        "longitude": lon,
        "parameters": "PS",  # Surface Pressure (kPa) - diário
        "community": community,
        "start": start,
        "end": end,
        "format": "JSON",
    }
    data = _power_get(url, params)
    series = (data.get("properties") or {}).get("parameter", {}).get("PS")
    if not series:
        return None
    return _latest_valid(series)


# ---------------- Função pública ---------------- #


def get_current_surface_pressure(latitude: float, longitude: float) -> float:
    """
    Retorna a pressão superficial atual (kPa) como número.
    Estratégia:
      1) Hourly/PS (últimos 5 dias) → último valor válido.
      2) Se vazio, Daily/PS → último valor válido.
      3) Se nada válido, retorna 0.0.
    Observação: -999.0 é tratado como 0.0 (sem dado).
    """
    today = datetime.now(timezone.utc).date()
    start = (today - timedelta(days=5)).strftime("%Y%m%d")
    end = today.strftime("%Y%m%d")

    # 1) Hourly com fallback de community
    for community in ("SB", "AG", "RE"):
        try:
            val = _fetch_hourly_ps(latitude, longitude, start, end, community)
            if val is not None:
                return round(val if val != -999.0 else 0.0, 2)
        except Exception:
            pass  # tenta próximo fallback

    # 2) Daily com fallback de community
    for community in ("SB", "AG", "RE"):
        try:
            val = _fetch_daily_ps(latitude, longitude, start, end, community)
            if val is not None:
                return round(val if val != -999.0 else 0.0, 2)
        except Exception:
            pass

    # 3) Nada válido
    return 0.0


# ---- Exemplo rápido ----
if __name__ == "__main__":
    lat, lon = -23.55, -46.63  # São Paulo
    ps_kpa = get_current_surface_pressure(lat, lon)
    print(f"Pressão superficial atual: {ps_kpa} kPa")
