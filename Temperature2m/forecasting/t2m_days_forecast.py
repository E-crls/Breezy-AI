import warnings

warnings.filterwarnings("ignore")

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Union, Optional, Tuple
from joblib import dump, load

# Prophet
from prophet import Prophet


def _prep_series(obj: Union[str, Path, pd.DataFrame, pd.Series]) -> pd.Series:
    """
    Aceita: caminho p/ CSV (colunas: date,t2m_mean, date=YYYYMMDD),
            DataFrame com colunas ['date','t2m_mean'],
            ou Series com índice datetime.
    Retorna uma pd.Series diária contínua, index=datetime, coluna única (t2m).
    """
    if isinstance(obj, (str, Path)):
        df = pd.read_csv(str(obj), dtype={"date": str})
    elif isinstance(obj, pd.DataFrame):
        df = obj.copy()
    elif isinstance(obj, pd.Series):
        s = obj.copy()
        if not isinstance(s.index, pd.DatetimeIndex):
            raise ValueError("A Series precisa ter índice datetime.")
        df = s.to_frame(name="t2m")
        df["date"] = df.index
    else:
        raise ValueError("Tipo de entrada não suportado.")

    # normaliza colunas
    if "date" not in df.columns:
        raise ValueError("Esperado campo 'date' na entrada.")
    if "t2m_mean" in df.columns and "t2m" not in df.columns:
        df = df.rename(columns={"t2m_mean": "t2m"})
    if "t2m" not in df.columns:
        raise ValueError("Esperado campo 't2m_mean' (ou 't2m') na entrada.")

    # parse datas (YYYYMMDD)
    if not np.issubdtype(df["date"].dtype, np.datetime64):
        df["date"] = pd.to_datetime(df["date"].astype(str), format="%Y%m%d", errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").set_index("date")

    # garante frequência diária contínua + interpolação suave
    idx = pd.date_range(df.index.min(), df.index.max(), freq="D")
    df = df.reindex(idx)
    df["t2m"] = df["t2m"].interpolate(limit_direction="both")
    return df["t2m"]


def _fit_prophet(series: pd.Series) -> Prophet:
    """Prophet com sazonalidade semanal + anual (ideal p/ clima com anos de histórico)."""
    dfp = pd.DataFrame({"ds": series.index, "y": series.values})
    m = Prophet(
        weekly_seasonality=True,
        yearly_seasonality=True,
        daily_seasonality=False,
        seasonality_mode="additive",
        changepoint_prior_scale=0.05,  # suave para evitar sobreajuste
    )
    m.fit(dfp)
    return m


def forecast3_hybrid(
    data: Union[str, Path, pd.DataFrame, pd.Series],
    prophet_model_path: Optional[Union[str, Path]] = None,
    save_trained_model_to: Optional[Union[str, Path]] = None,
    return_as_csv_string: bool = True,
    round_decimals: int = 3,
) -> Union[str, Tuple[float, float, float]]:
    """
    HÍBRIDO: Naive (T+1) + Prophet (T+2, T+3).
    - Se `prophet_model_path` for fornecido e existir, o Prophet é carregado.
    - Caso contrário, o Prophet é treinado nos dados e (opcionalmente) salvo em `save_trained_model_to`.
    Retorna: string "v1,v2,v3" ou tupla (v1, v2, v3).
    """
    y = _prep_series(data)
    if len(y) < 14:
        # com pouquíssimos pontos o Prophet pode instabilizar; ainda assim tentamos
        warnings.warn("Série muito curta (<14 pontos). Resultados podem ser instáveis.")

    # T+1 (Naive)
    t1 = float(y.iloc[-1])

    # Prophet para T+2 e T+3
    model: Optional[Prophet] = None
    if prophet_model_path and Path(prophet_model_path).exists():
        model = load(prophet_model_path)
    else:
        model = _fit_prophet(y)
        if save_trained_model_to is not None:
            dump(model, save_trained_model_to)

    future = model.make_future_dataframe(periods=3, freq="D", include_history=False)
    fc = model.predict(future)[["ds", "yhat"]].sort_values("ds").reset_index(drop=True)

    # yhat[0] é T+1 do Prophet — mas usamos Naive para T+1.
    # Logo, tomamos T+2 = yhat[1], T+3 = yhat[2].
    if len(fc) < 3:
        raise RuntimeError("O Prophet não retornou 3 passos de previsão.")

    t2 = float(fc.loc[1, "yhat"])
    t3 = float(fc.loc[2, "yhat"])

    if return_as_csv_string:
        return f"{round(t1, round_decimals)},{round(t2, round_decimals)},{round(t3, round_decimals)}"
    else:
        # valores brutos (sem arredondar)
        return (t1, t2, t3)


# -------------------------
# EXEMPLOS DE USO
# -------------------------
# 1) Entrada por caminho p/ CSV:
# print(forecast3_hybrid(r"POWER\T2M\DAYS\t2m_days.csv",
#                        prophet_model_path="prophet_model.pkl",         # opcional (carrega)
#                        save_trained_model_to="prophet_model.pkl",       # opcional (salva)
#                        return_as_csv_string=True))

# 2) Entrada por DataFrame (se você já tiver em memória):
df = pd.read_csv(r"t2m_days.csv", dtype={"date": str})
print(forecast3_hybrid(df))

# 3) Retornar tupla de floats em vez de string:
# int(forecast3_hybrid(r"t2m_days.csv", return_as_csv_string=False))
