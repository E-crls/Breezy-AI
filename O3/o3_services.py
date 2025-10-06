"""
Módulo de Serviços de O₃ (Ozônio)
Fornece dados de O₃ troposférico (TEMPO) e terrestre (OpenAQ)
"""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
import os

# Importar extratores desenvolvidos
from tempo_o3_extractor_rigorous import TEMPOO3Extractor
from openaq_extractor_final import OpenAQExtractor


# Credenciais (podem ser passadas como parâmetros ou variáveis de ambiente)
NASA_USERNAME = "RSON"
NASA_PASSWORD = "aHag7EbfcN4rpng."
OPENAQ_API_KEY = "17c2e047f74a2364d2c1e0b7a77af08d21318b84fd1a5ab4f6e16bf14fdab3d5"
STATIONS_CSV_PATH = os.path.join(os.path.dirname(__file__), "openaq_stations_usa.csv")


def get_current_o3_tropospheric_hourly(latitude: float, longitude: float) -> Optional[float]:
    """
    Retorna o valor de O₃ troposférico por hora atual baseado apenas no TEMPO

    Args:
        latitude: Latitude da localização
        longitude: Longitude da localização

    Returns:
        Float com valor de O₃ troposférico (μg/m³) ou None se não houver coleta
    """
    try:
        # Inicializar extrator TEMPO
        tempo_extractor = TEMPOO3Extractor(NASA_USERNAME, NASA_PASSWORD)

        # Buscar apenas a última hora disponível (margem de 3 horas)
        end_datetime = datetime.utcnow()
        start_datetime = end_datetime - timedelta(hours=3)  # Margem pequena

        # Extrair dados
        df_o3 = tempo_extractor.extract_o3_timeseries(
            lat=latitude, lon=longitude, start_datetime=start_datetime, end_datetime=end_datetime
        )

        if len(df_o3) == 0:
            return None

        # Pegar APENAS o valor mais recente
        df_o3 = df_o3.sort_values("timestamp", ascending=False)
        latest_value = df_o3.iloc[0]["value"]
        latest_timestamp = df_o3.iloc[0]["timestamp"]

        print(f"   ✅ Última hora TEMPO: {latest_value:.2f} μg/m³ em {latest_timestamp}")

        return float(latest_value)

    except Exception as e:
        print(f"   ❌ Erro ao extrair O₃ troposférico: {e}")
        return None


def get_current_o3_ground_hourly(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Retorna O₃ terrestre por hora atual baseado no OpenAQ

    Retorna:
    - Última coleta: OpenAQ (valor mais recente)
    - 1000 pontos históricos: OpenAQ (médias horárias)

    Args:
        latitude: Latitude da localização
        longitude: Longitude da localização

    Returns:
        Dict com:
        - current_value: float (última coleta OpenAQ)
        - current_timestamp: datetime
        - historical_data: DataFrame com 1000 pontos horários
        - data_csv: string CSV formatado
    """
    try:
        # ====================================================================
        # EXTRAIR DADOS OpenAQ
        # ====================================================================

        openaq_extractor = OpenAQExtractor(OPENAQ_API_KEY, STATIONS_CSV_PATH)

        end_datetime = datetime.utcnow()
        # Buscar últimas 1100 horas (~46 dias) para garantir 1000 pontos
        start_datetime = end_datetime - timedelta(hours=1100)

        df_openaq = openaq_extractor.extract_data(
            lat=latitude,
            lon=longitude,
            parameter="o3",
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            max_distance_km=100,
        )

        if len(df_openaq) == 0:
            print(f"   ❌ Sem dados OpenAQ disponíveis")
            return {
                "current_value": None,
                "current_timestamp": None,
                "historical_count": 0,
                "historical_data": pd.DataFrame(),
                "data_csv": "",
            }

        # ====================================================================
        # PROCESSAR DADOS
        # ====================================================================

        # Ordenar por timestamp (mais recente primeiro)
        df_openaq = df_openaq.sort_values("timestamp", ascending=False).reset_index(drop=True)

        # Pegar valor mais recente
        current_value = df_openaq.iloc[0]["value"]
        current_timestamp = df_openaq.iloc[0]["timestamp"]

        print(f"   ✅ OpenAQ: {current_value:.2f} μg/m³ em {current_timestamp}")

        # Renomear coluna value para o3_ug_m3
        df_openaq = df_openaq.rename(columns={"value": "o3_ug_m3"})

        # Limitar a 1000 pontos mais recentes
        if len(df_openaq) > 1000:
            df_openaq = df_openaq.head(1000).reset_index(drop=True)

        # ====================================================================
        # FORMATAR SAÍDA
        # ====================================================================

        # Gerar CSV
        csv_output = df_openaq.to_csv(index=False)

        return {
            "current_value": float(current_value),
            "current_timestamp": current_timestamp.isoformat()
            if hasattr(current_timestamp, "isoformat")
            else str(current_timestamp),
            "historical_count": len(df_openaq),
            "historical_data": df_openaq,
            "data_csv": csv_output,
        }

    except Exception as e:
        print(f"Erro ao extrair O₃ terrestre horário: {e}")
        import traceback

        traceback.print_exc()
        return {
            "current_value": None,
            "current_timestamp": None,
            "historical_count": 0,
            "historical_data": pd.DataFrame(),
            "data_csv": "",
        }


def get_current_o3_ground_daily(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Retorna O₃ terrestre diário atual baseado no OpenAQ

    Retorna:
    - Última coleta: OpenAQ (média do dia atual)
    - 44 dias históricos: OpenAQ (médias diárias)

    Args:
        latitude: Latitude da localização
        longitude: Longitude da localização

    Returns:
        Dict com:
        - current_value: float (média diária atual OpenAQ)
        - current_date: date
        - historical_data: DataFrame com 44 dias (médias diárias OpenAQ)
        - data_csv: string CSV formatado
    """
    try:
        # ====================================================================
        # EXTRAIR DADOS OpenAQ
        # ====================================================================

        openaq_extractor = OpenAQExtractor(OPENAQ_API_KEY, STATIONS_CSV_PATH)

        end_datetime = datetime.utcnow()
        # Buscar últimos 50 dias para garantir 44 dias com dados
        start_datetime = end_datetime - timedelta(days=50)

        df_openaq = openaq_extractor.extract_data(
            lat=latitude,
            lon=longitude,
            parameter="o3",
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            max_distance_km=100,
        )

        if len(df_openaq) == 0:
            print(f"   ❌ Sem dados OpenAQ disponíveis")
            return {
                "current_value": None,
                "current_date": None,
                "historical_count": 0,
                "historical_data": pd.DataFrame(),
                "data_csv": "",
            }

        # ====================================================================
        # PROCESSAR DADOS - MÉDIAS DIÁRIAS
        # ====================================================================

        # Converter para médias diárias
        df_openaq["date"] = pd.to_datetime(df_openaq["timestamp"]).dt.date
        df_daily = df_openaq.groupby("date")["value"].mean().reset_index()
        df_daily = df_daily.rename(columns={"value": "o3_ug_m3"})
        df_daily = df_daily.sort_values("date", ascending=False).reset_index(drop=True)

        # Pegar valor do dia mais recente
        current_value = df_daily.iloc[0]["o3_ug_m3"]
        current_date = df_daily.iloc[0]["date"]

        print(f"   ✅ OpenAQ: {current_value:.2f} μg/m³ (média diária de {current_date})")

        # Limitar a 44 dias mais recentes
        if len(df_daily) > 44:
            df_daily = df_daily.head(44).reset_index(drop=True)

        # ====================================================================
        # FORMATAR SAÍDA
        # ====================================================================

        # Gerar CSV
        csv_output = df_daily.to_csv(index=False)

        return {
            "current_value": float(current_value),
            "current_date": current_date.isoformat() if hasattr(current_date, "isoformat") else str(current_date),
            "historical_count": len(df_daily),
            "historical_data": df_daily,
            "data_csv": csv_output,
        }

    except Exception as e:
        print(f"Erro ao extrair O₃ terrestre diário: {e}")
        import traceback

        traceback.print_exc()
        return {
            "current_value": None,
            "current_date": None,
            "historical_count": 0,
            "historical_data": pd.DataFrame(),
            "data_csv": "",
        }


# ============================================================================
# EXEMPLO DE USO
# ============================================================================

if __name__ == "__main__":
    # Los Angeles
    LAT = 34.0522
    LON = -118.2437

    print("=" * 80)
    print("TESTE: Serviços de O₃")
    print("=" * 80)
    print(f"Localização: Los Angeles ({LAT}, {LON})")
    print()

    # ========================================================================
    # TESTE 1: O₃ Troposférico (TEMPO)
    # ========================================================================
    print("\n" + "=" * 80)
    print("TESTE 1: get_current_o3_tropospheric_hourly()")
    print("=" * 80)

    tropo_value = get_current_o3_tropospheric_hourly(LAT, LON)

    if tropo_value is not None:
        print(f"\n✅ O₃ Troposférico: {tropo_value:.2f} μg/m³")
    else:
        print(f"\n⚠️  Sem dados TEMPO disponíveis")

    # ========================================================================
    # TESTE 2: O₃ Terrestre Horário (OpenAQ - 1000 pontos)
    # ========================================================================
    print("\n" + "=" * 80)
    print("TESTE 2: get_current_o3_ground_hourly()")
    print("=" * 80)

    hourly_result = get_current_o3_ground_hourly(LAT, LON)

    print(f"\n✅ Valor atual: {hourly_result['current_value']}")
    print(f"   Timestamp: {hourly_result['current_timestamp']}")
    print(f"   Pontos históricos: {hourly_result['historical_count']}")

    if hourly_result["historical_count"] > 0:
        print(f"\n   Primeiras 5 linhas:")
        print(hourly_result["historical_data"].head())

        # Salvar CSV
        with open("o3_hourly.csv", "w") as f:
            f.write(hourly_result["data_csv"])
        print(f"\n   ✅ Salvo em: o3_hourly.csv")

    # ========================================================================
    # TESTE 3: O₃ Terrestre Diário (OpenAQ - 44 dias)
    # ========================================================================
    print("\n" + "=" * 80)
    print("TESTE 3: get_current_o3_ground_daily()")
    print("=" * 80)

    daily_result = get_current_o3_ground_daily(LAT, LON)

    print(f"\n✅ Valor atual: {daily_result['current_value']}")
    print(f"   Data: {daily_result['current_date']}")
    print(f"   Dias históricos: {daily_result['historical_count']}")

    if daily_result["historical_count"] > 0:
        print(f"\n   Primeiras 5 linhas:")
        print(daily_result["historical_data"].head())

        # Salvar CSV
        with open("o3_daily.csv", "w") as f:
            f.write(daily_result["data_csv"])
        print(f"\n   ✅ Salvo em: o3_daily.csv")

    print("\n" + "=" * 80)
    print("TESTES CONCLUÍDOS")
    print("=" * 80)
