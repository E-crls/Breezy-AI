import pandas as pd
import numpy as np
import joblib


def _load_hourly_for_infer(csv_path_or_str):
    """Lê CSV 'timestamp,ws2m' (YYYYMMDDHH) e devolve série horária contínua."""
    if isinstance(csv_path_or_str, str) and "\n" in csv_path_or_str:
        import io

        df = pd.read_csv(io.StringIO(csv_path_or_str))
    else:
        df = pd.read_csv(csv_path_or_str)
    df["timestamp"] = pd.to_datetime(df["timestamp"].astype(str), format="%Y%m%d%H")
    df = df.set_index("timestamp").sort_index()
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    full = pd.date_range(df.index.min(), df.index.max(), freq="H")
    df = df.reindex(full)
    df.rename_axis("timestamp", inplace=True)
    df["ws2m"] = df["ws2m"].interpolate(method="time").ffill().bfill()
    return df["ws2m"].astype(float)


def predict_ws2m_next24(csv_input_or_path, model_path="ws2m_rf_hourly.joblib", decimals=2, clip_min=0.0) -> str:
    """
    Carrega o modelo salvo e retorna APENAS os próximos 24 pontos como string 'v1,v2,...,v24'.
    clip_min=0.0 evita valores negativos para velocidade do vento.
    """
    y = _load_hourly_for_infer(csv_input_or_path)
    bundle = joblib.load(model_path)
    pipe = bundle["model"]
    cols = bundle["cols"]
    LAGS_SHORT = bundle["lags_short"]
    WEEKLY_LAGS = tuple(L for L in bundle["weekly_lags"] if L < len(y))
    ROLLS = bundle["roll_windows"]

    y_work = y.copy()
    preds = []
    last_ts = y.index[-1]

    for k in range(1, 25):
        ts_k = last_ts + pd.Timedelta(hours=k)

        feats = {f"lag_{L}": y_work.iloc[-L] for L in range(1, LAGS_SHORT + 1)}
        for L in WEEKLY_LAGS:
            feats[f"lag_{L}"] = y_work.iloc[-L]
        for w in ROLLS:
            w_eff = min(w, len(y_work))
            feats[f"roll_mean_{w}"] = y_work.iloc[-w_eff:].mean()
            feats[f"roll_std_{w}"] = y_work.iloc[-w_eff:].std(ddof=0)

        # calendário
        feats["sin_h"] = np.sin(2 * np.pi * ts_k.hour / 24)
        feats["cos_h"] = np.cos(2 * np.pi * ts_k.hour / 24)
        feats["sin_w"] = np.sin(2 * np.pi * ts_k.dayofweek / 7)
        feats["cos_w"] = np.cos(2 * np.pi * ts_k.dayofweek / 7)

        Xi = pd.DataFrame([feats], index=[ts_k]).reindex(columns=cols, fill_value=0.0)
        y_hat = float(pipe.predict(Xi)[0])
        if clip_min is not None:
            y_hat = max(y_hat, clip_min)
        preds.append(y_hat)
        y_work = pd.concat([y_work, pd.Series([y_hat], index=[ts_k])])

    return ",".join(f"{v:.{decimals}f}" for v in preds)


# Exemplo de uso:
# 1) Treinar e salvar:
# train_and_save_best_ws_model("ws_hours.csv", "ws2m_rf_hourly.joblib")
# 2) Inferência:
s = predict_ws2m_next24("ws_hours.csv", "ws2m_rf_hourly.joblib")
print(s)  # retorna apenas "v1,v2,...,v24"
