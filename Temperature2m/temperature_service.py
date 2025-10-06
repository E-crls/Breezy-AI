import requests
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional, Tuple, Iterable

# ---------------- Helpers ---------------- #


def _power_get(url: str, params: Dict[str, Any]) -> Dict[str, Any]:
    r = requests.get(url, params=params, timeout=30, headers={"User-Agent": "t2m-service/1.0"})
    r.raise_for_status()
    return r.json()


def _latest_valid(series: Dict[str, Any]) -> Optional[float]:
    """
    Recebe um dict { 'YYYYMMDDHH' ou 'YYYYMMDD': valor } e devolve o último valor válido.
    Considera válido: numérico, não None, != -999.0.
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
    # 'YYYYMMDDHH' ou 'YYYYMMDD' ordenam corretamente como string
    latest_ts, latest_val = max(valid, key=lambda kv: kv[0])
    return latest_val


def _fetch_hourly_t2m(lat: float, lon: float, start: str, end: str, community: str) -> Optional[float]:
    url = "https://power.larc.nasa.gov/api/temporal/hourly/point"
    params = {
        "latitude": lat,
        "longitude": lon,
        "parameters": "T2M",
        "community": community,  # SB → AG → RE
        "start": start,
        "end": end,
        "time-standard": "UTC",
        "format": "JSON",
    }
    data = _power_get(url, params)
    series = (data.get("properties") or {}).get("parameter", {}).get("T2M")
    if not series:
        return None
    return _latest_valid(series)


def _fetch_daily(
    lat: float, lon: float, params_list: Iterable[str], start: str, end: str, community: str
) -> Dict[str, Optional[float]]:
    """
    Busca parâmetros diários (ex.: T2M, T2M_MIN, T2M_MAX) e retorna último valor válido de cada um que existir.
    """
    url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        "latitude": lat,
        "longitude": lon,
        "parameters": ",".join(params_list),
        "community": community,
        "start": start,
        "end": end,
        "format": "JSON",
    }
    data = _power_get(url, params)
    param_block = (data.get("properties") or {}).get("parameter", {}) or {}
    out: Dict[str, Optional[float]] = {}
    for p in params_list:
        series = param_block.get(p)
        out[p] = _latest_valid(series) if series else None
    return out


# ---------------- Função pública ---------------- #


def get_current_t2m(latitude: float, longitude: float) -> float:
    """
    Retorna a temperatura atual a 2 m (°C) como número.
    Estratégia:
      1) Hourly/T2M (últimos N dias) → último valor válido.
      2) Fallback Daily/T2M → último valor válido.
      3) Fallback Daily/(T2M_MIN+T2M_MAX)/2 → último valor válido.
      4) Se nada válido, 0.0.
    -999.0 é tratado como 0.0.
    """
    # Janela: 5 dias para aumentar chance de pegar valor válido recente
    today = datetime.now(timezone.utc).date()
    start = (today - timedelta(days=5)).strftime("%Y%m%d")
    end = today.strftime("%Y%m%d")

    # 1) Hourly com fallback de community
    for community in ("SB", "AG", "RE"):
        try:
            val = _fetch_hourly_t2m(latitude, longitude, start, end, community)
            if val is not None:
                return round(val if val != -999.0 else 0.0, 2)
        except Exception:
            # ignora e tenta próxima opção
            pass

    # 2) Daily/T2M com fallback de community
    for community in ("SB", "AG", "RE"):
        try:
            daily = _fetch_daily(latitude, longitude, ["T2M"], start, end, community)
            if daily.get("T2M") is not None:
                val = daily["T2M"]
                return round(val if val != -999.0 else 0.0, 2)
        except Exception:
            pass

    # 3) Daily T2M_MIN/T2M_MAX (média)
    for community in ("SB", "AG", "RE"):
        try:
            daily = _fetch_daily(latitude, longitude, ["T2M_MIN", "T2M_MAX"], start, end, community)
            tmin, tmax = daily.get("T2M_MIN"), daily.get("T2M_MAX")
            if tmin is not None and tmax is not None:
                val = (tmin + tmax) / 2.0
                return round(val if val != -999.0 else 0.0, 2)
        except Exception:
            pass

    # 4) Nada válido
    return 0.0


# ---- Exemplo rápido ----
if __name__ == "__main__":
    lat, lon = -23.55, -46.63  # São Paulo
    t2m_c = get_current_t2m(lat, lon)
    print(f"Temperatura atual a 2m: {t2m_c} °C")
