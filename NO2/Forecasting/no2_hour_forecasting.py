import io
import pandas as pd
import numpy as np
import joblib

LAGS = 24
MODEL_PATH = "rf_no2_hour_pipeline.joblib"


def _load_csv(csv_input):
    """Aceita caminho de arquivo ou string CSV; retorna DataFrame com índice datetime."""
    if isinstance(csv_input, str) and "\n" in csv_input:
        df = pd.read_csv(io.StringIO(csv_input), parse_dates=["timestamp"])
    else:
        df = pd.read_csv(csv_input, parse_dates=["timestamp"])
    df = df.set_index("timestamp").sort_index()
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    return df


def predict_next_24_from_csv(csv_input, model_path: str = MODEL_PATH, decimals: int = 2):
    """
    Lê o csv (arquivo ou string), carrega o modelo salvo e gera 24 previsões futuras.
    Retorna apenas a string 'v1,v2,...,v24' com os valores arredondados.
    """
    # Carregar dados
    df = _load_csv(csv_input)
    series = df["no2_ug_m3"].astype(float).copy()

    if len(series) < LAGS:
        raise ValueError(f"São necessários pelo menos {LAGS} pontos para iniciar a previsão.")

    # Carregar pipeline treinado
    pipe = joblib.load(model_path)

    # Semente inicial: últimos 24 valores observados
    window = list(series.iloc[-LAGS:].values)
    preds = []

    # Previsão iterativa (multi-step) 24 passos à frente
    for _ in range(24):
        # Monta [lag_1..lag_24] com base na janela atual (lag_1 = último valor)
        features = np.array(window[::-1])  # inverte: último vira lag_1
        features = features.reshape(1, -1)
        y_hat = float(pipe.predict(features)[0])
        preds.append(y_hat)

        # Atualiza janela para próxima iteração
        window.append(y_hat)
        window = window[-LAGS:]

    # Formatação: "v1,v2,...,v24" com N casas decimais
    fmt = f"{{:.{decimals}f}}"
    out = ",".join(fmt.format(v) for v in preds)
    return out
