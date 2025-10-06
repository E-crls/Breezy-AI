"""
Módulo de Serviços de NO2
Fornece dados de NO2 troposférico (TEMPO) e terrestre com correções (TEMPO + OpenAQ)
"""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
import os

# Importar extratores desenvolvidos
from tempo_no2_extractor_rigorous import TEMPONO2ExtractorScientific as TEMPONO2Extractor
from openaq_extractor_final import OpenAQExtractor


# Credenciais (podem ser passadas como parâmetros ou variáveis de ambiente)
NASA_USERNAME = "RSON"
NASA_PASSWORD = "aHag7EbfcN4rpng."
OPENAQ_API_KEY = "17c2e047f74a2364d2c1e0b7a77af08d21318b84fd1a5ab4f6e16bf14fdab3d5"
STATIONS_CSV_PATH = os.path.join(os.path.dirname(__file__), "openaq_stations_usa.csv")


def get_current_no2_tropospheric_hourly(latitude: float, longitude: float) -> Optional[float]:
    """
    Retorna o valor de NO2 troposférico por hora atual baseado apenas no TEMPO

    Args:
        latitude: Latitude da localização
        longitude: Longitude da localização

    Returns:
        Float com valor de NO2 troposférico (μg/m³) ou None se não houver coleta
    """
    try:
        # Inicializar extrator TEMPO
        tempo_extractor = TEMPONO2Extractor(NASA_USERNAME, NASA_PASSWORD)

        # Buscar apenas a última hora disponível (margem de 3 horas)
        end_datetime = datetime.utcnow()
        start_datetime = end_datetime - timedelta(hours=3)  # Margem pequena

        # Extrair dados
        df_no2 = tempo_extractor.extract_no2_timeseries(
            lat=latitude, lon=longitude, start_datetime=start_datetime, end_datetime=end_datetime
        )

        if len(df_no2) == 0:
            return None

        # Pegar APENAS o valor mais recente
        df_no2 = df_no2.sort_values("timestamp", ascending=False)
        latest_value = df_no2.iloc[0]["value"]
        latest_timestamp = df_no2.iloc[0]["timestamp"]

        print(f"   ✅ Última hora TEMPO: {latest_value:.2f} μg/m³ em {latest_timestamp}")

        return float(latest_value)

    except Exception as e:
        print(f"   ❌ Erro ao extrair NO2 troposférico: {e}")
        return None


def get_current_no2_ground_corrected(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Retorna NO2 terrestre por hora atual baseado no TEMPO com correções de bases terrestres do OpenAQ

    Retorna:
    - Última coleta: TEMPO + OpenAQ (correção científica)
    - 1000 pontos históricos: Apenas OpenAQ (médias horárias)

    Args:
        latitude: Latitude da localização
        longitude: Longitude da localização

    Returns:
        Dict com:
        - current_value: float (última coleta TEMPO + OpenAQ)
        - current_timestamp: datetime
        - historical_data: DataFrame com 1000 pontos horários (apenas OpenAQ)
        - data_csv: string CSV formatado
    """
    try:
        # ====================================================================
        # 1. ÚLTIMA HORA: TEMPO
        # ====================================================================

        # Buscar apenas a última hora disponível do TEMPO
        # TEMPO tem dados a cada ~hora, então buscar últimas 3 horas para garantir
        tempo_extractor = TEMPONO2Extractor(NASA_USERNAME, NASA_PASSWORD)
        end_datetime = datetime.utcnow()
        start_datetime = end_datetime - timedelta(hours=3)  # Margem pequena

        df_tempo = tempo_extractor.extract_no2_timeseries(
            lat=latitude, lon=longitude, start_datetime=start_datetime, end_datetime=end_datetime
        )

        if len(df_tempo) > 0:
            # Pegar APENAS o valor mais recente
            df_tempo = df_tempo.sort_values("timestamp", ascending=False)
            current_value_tempo = df_tempo.iloc[0]["no2_ug_m3"]
            current_timestamp = df_tempo.iloc[0]["timestamp"]
            print(f"   ✅ TEMPO: {current_value_tempo:.2f} μg/m³ em {current_timestamp}")
        else:
            current_value_tempo = None
            current_timestamp = None
            print(f"   ⚠️  TEMPO: Sem dados disponíveis")

        # ====================================================================
        # 2. CORREÇÃO COM OpenAQ
        # ====================================================================

        openaq_extractor = OpenAQExtractor(OPENAQ_API_KEY, STATIONS_CSV_PATH)

        if current_timestamp:
            # Buscar dados OpenAQ próximos ao timestamp TEMPO (±1 hora)
            df_openaq_current = openaq_extractor.extract_data(
                lat=latitude,
                lon=longitude,
                parameter="no2",  # ✅ Corrigido: parameter, não pollutant
                start_datetime=current_timestamp - timedelta(hours=1),
                end_datetime=current_timestamp + timedelta(hours=1),
                max_distance_km=100,
            )

            if len(df_openaq_current) > 0:
                # Pegar valor OpenAQ mais próximo do timestamp TEMPO
                df_openaq_current["time_diff"] = abs(
                    pd.to_datetime(df_openaq_current["timestamp"]) - pd.to_datetime(current_timestamp)
                )
                df_openaq_current = df_openaq_current.sort_values("time_diff")
                openaq_value = df_openaq_current.iloc[0]["value"]  # ✅ Corrigido: value, não no2_ug_m3

                # Correção científica: média entre TEMPO e OpenAQ
                current_value = (current_value_tempo + openaq_value) / 2
                print(f"   ✅ OpenAQ: {openaq_value:.2f} μg/m³")
                print(f"   ✅ CORRIGIDO: {current_value:.2f} μg/m³ (média TEMPO+OpenAQ)")
            else:
                current_value = current_value_tempo
                print(f"   ⚠️  OpenAQ: Sem dados próximos, usando apenas TEMPO")
        else:
            # Se não tem TEMPO, usar apenas OpenAQ mais recente
            df_openaq_current = openaq_extractor.extract_data(
                lat=latitude,
                lon=longitude,
                parameter="no2",
                start_datetime=end_datetime - timedelta(hours=3),
                end_datetime=end_datetime,
                max_distance_km=100,
            )

            if len(df_openaq_current) > 0:
                df_openaq_current = df_openaq_current.sort_values("timestamp", ascending=False)
                current_value = df_openaq_current.iloc[0]["value"]
                current_timestamp = df_openaq_current.iloc[0]["timestamp"]
                print(f"   ✅ OpenAQ: {current_value:.2f} μg/m³ (sem TEMPO disponível)")
            else:
                current_value = None
                current_timestamp = None
                print(f"   ❌ Sem dados disponíveis (TEMPO e OpenAQ)")

        # ====================================================================
        # 3. HISTÓRICO: 999 PONTOS OpenAQ (excluindo a última hora)
        # ====================================================================

        # Buscar últimas 1000 horas (~42 dias), mas vamos usar apenas 999
        # A última hora já foi extraída com TEMPO + OpenAQ
        historical_end = end_datetime - timedelta(hours=1)  # Excluir última hora
        historical_start = historical_end - timedelta(hours=1100)  # Margem

        df_historical = openaq_extractor.extract_data(
            lat=latitude,
            lon=longitude,
            parameter="no2",
            start_datetime=historical_start,
            end_datetime=historical_end,
            max_distance_km=100,
        )

        if len(df_historical) > 0:
            # Renomear coluna value para no2_ug_m3
            df_historical = df_historical.rename(columns={"value": "no2_ug_m3"})

            # Limitar a 999 pontos mais recentes (excluindo a última hora)
            if len(df_historical) > 999:
                df_historical = df_historical.tail(999).reset_index(drop=True)

        # ====================================================================
        # 4. COMBINAR: Última hora (TEMPO+OpenAQ) + 999 horas (OpenAQ)
        # ====================================================================

        # Se temos valor atual, adicionar ao início do histórico
        if current_value is not None and current_timestamp is not None:
            # Criar DataFrame com valor atual (TEMPO + OpenAQ)
            df_current = pd.DataFrame({"timestamp": [current_timestamp], "no2_ug_m3": [current_value]})

            # Combinar: 1 hora (TEMPO+OpenAQ) + 999 horas (OpenAQ) = 1000 total
            df_combined = pd.concat([df_current, df_historical], ignore_index=True)
            df_combined = df_combined.drop_duplicates(subset=["timestamp"], keep="first")
            df_combined = df_combined.sort_values("timestamp", ascending=False).reset_index(drop=True)

            # Limitar a 1000 pontos
            if len(df_combined) > 1000:
                df_combined = df_combined.head(1000)
        else:
            # Se não tem TEMPO, usar apenas OpenAQ (1000 pontos)
            df_combined = df_historical

        # ====================================================================
        # 5. FORMATAR SAÍDA
        # ====================================================================

        # Gerar CSV
        csv_output = df_combined.to_csv(index=False)

        return {
            "current_value": float(current_value) if current_value is not None else None,
            "current_timestamp": current_timestamp.isoformat() if current_timestamp else None,
            "historical_count": len(df_combined),
            "historical_data": df_combined,
            "data_csv": csv_output,
        }

    except Exception as e:
        print(f"Erro ao extrair NO2 corrigido: {e}")
        return {
            "current_value": None,
            "current_timestamp": None,
            "historical_count": 0,
            "historical_data": pd.DataFrame(),
            "data_csv": "",
        }


def get_current_no2_daily_ground_corrected(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Retorna NO2 terrestre diário atual baseado no TEMPO com correções de bases terrestres do OpenAQ

    Retorna:
    - Última coleta: TEMPO + OpenAQ (média do dia atual)
    - 40 dias históricos: Apenas OpenAQ (1000 horas → médias diárias)

    Args:
        latitude: Latitude da localização
        longitude: Longitude da localização

    Returns:
        Dict com:
        - current_value: float (média diária atual TEMPO + OpenAQ)
        - current_date: date
        - historical_data: DataFrame com 40 dias (médias diárias OpenAQ)
        - data_csv: string CSV formatado
    """
    try:
        # ====================================================================
        # 1. ÚLTIMA COLETA: TEMPO + OpenAQ (Média do dia atual)
        # ====================================================================

        # Extrair dados TEMPO do dia atual
        tempo_extractor = TEMPONO2Extractor(NASA_USERNAME, NASA_PASSWORD)
        end_datetime = datetime.utcnow()
        start_of_day = end_datetime.replace(hour=0, minute=0, second=0, microsecond=0)

        df_tempo_today = tempo_extractor.extract_no2_timeseries(
            lat=latitude, lon=longitude, start_datetime=start_of_day, end_datetime=end_datetime
        )

        if len(df_tempo_today) > 0:
            current_value_tempo = df_tempo_today["no2_ug_m3"].mean()
            current_date = end_datetime.date()
        else:
            current_value_tempo = None
            current_date = None

        # Extrair valor OpenAQ do dia atual
        openaq_extractor = OpenAQExtractor(OPENAQ_API_KEY, STATIONS_CSV_PATH)

        df_openaq_today = openaq_extractor.extract_data(
            lat=latitude,
            lon=longitude,
            parameter="no2",
            start_datetime=start_of_day,
            end_datetime=end_datetime,
            max_distance_km=100,
        )

        if len(df_openaq_today) > 0:
            current_value_openaq = df_openaq_today["value"].mean()

            if current_value_tempo is not None:
                # Correção: média entre TEMPO e OpenAQ
                current_value = (current_value_tempo + current_value_openaq) / 2
            else:
                current_value = current_value_openaq

            if current_date is None:
                current_date = end_datetime.date()
        else:
            current_value = current_value_tempo

        # ====================================================================
        # 2. HISTÓRICO: 39 DIAS OpenAQ (excluindo o dia atual)
        # ====================================================================

        # Buscar últimas 1000 horas (~42 dias), mas excluir o dia atual
        # O dia atual já foi extraído com TEMPO + OpenAQ
        yesterday = start_of_day - timedelta(days=1)
        historical_start = yesterday - timedelta(days=45)  # Margem

        df_historical = openaq_extractor.extract_data(
            lat=latitude,
            lon=longitude,
            parameter="no2",
            start_datetime=historical_start,
            end_datetime=start_of_day,  # Até o início do dia atual (excluindo hoje)
            max_distance_km=100,
        )

        if len(df_historical) > 0:
            # Converter para médias diárias
            df_historical["date"] = pd.to_datetime(df_historical["timestamp"]).dt.date
            df_daily = df_historical.groupby("date")["value"].mean().reset_index()
            df_daily = df_daily.rename(columns={"value": "no2_ug_m3"})  # Renomear coluna
            df_daily = df_daily.sort_values("date", ascending=False).reset_index(drop=True)

            # Limitar a 39 dias (excluindo o dia atual)
            if len(df_daily) > 39:
                df_daily = df_daily.head(39)
        else:
            df_daily = pd.DataFrame(columns=["date", "no2_ug_m3"])

        # ====================================================================
        # 3. COMBINAR: Dia atual (TEMPO+OpenAQ) + 39 dias (OpenAQ)
        # ====================================================================

        if current_value is not None and current_date is not None:
            # Criar DataFrame com valor atual (TEMPO + OpenAQ)
            df_current = pd.DataFrame({"date": [current_date], "no2_ug_m3": [current_value]})

            # Combinar: 1 dia (TEMPO+OpenAQ) + 39 dias (OpenAQ) = 40 total
            df_combined = pd.concat([df_current, df_daily], ignore_index=True)
            df_combined = df_combined.drop_duplicates(subset=["date"], keep="first")
            df_combined = df_combined.sort_values("date", ascending=False).reset_index(drop=True)

            # Limitar a 40 dias
            if len(df_combined) > 40:
                df_combined = df_combined.head(40)
        else:
            # Se não tem TEMPO, usar apenas OpenAQ (40 dias)
            df_combined = df_daily

        # ====================================================================
        # 5. FORMATAR SAÍDA
        # ====================================================================

        # Gerar CSV
        csv_output = df_combined.to_csv(index=False)

        return {
            "current_value": float(current_value) if current_value is not None else None,
            "current_date": current_date.isoformat() if current_date else None,
            "historical_count": len(df_combined),
            "historical_data": df_combined,
            "data_csv": csv_output,
        }

    except Exception as e:
        print(f"Erro ao extrair NO2 diário corrigido: {e}")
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
    print("🧪 TESTE DOS SERVIÇOS DE NO2")
    print("=" * 80)

    # Teste 1: NO2 Troposférico
    print("\n1️⃣  NO2 TROPOSFÉRICO (TEMPO apenas)")
    print("-" * 80)
    value_tropo = get_current_no2_tropospheric_hourly(LAT, LON)
    print(f"Valor atual: {value_tropo} μg/m³")

    # Teste 2: NO2 Horário Corrigido
    print("\n2️⃣  NO2 HORÁRIO CORRIGIDO (TEMPO + OpenAQ)")
    print("-" * 80)
    result_hourly = get_current_no2_ground_corrected(LAT, LON)
    print(f"Valor atual: {result_hourly['current_value']} μg/m³")
    print(f"Timestamp: {result_hourly['current_timestamp']}")
    print(f"Pontos históricos: {result_hourly['historical_count']}")
    print(f"\nPrimeiras 5 linhas do CSV:")
    print(result_hourly["data_csv"].split("\n")[:6])

    # Teste 3: NO2 Diário Corrigido
    print("\n3️⃣  NO2 DIÁRIO CORRIGIDO (TEMPO + OpenAQ)")
    print("-" * 80)
    result_daily = get_current_no2_daily_ground_corrected(LAT, LON)
    print(f"Valor atual: {result_daily['current_value']} μg/m³")
    print(f"Data: {result_daily['current_date']}")
    print(f"Dias históricos: {result_daily['historical_count']}")
    print(f"\nPrimeiras 5 linhas do CSV:")
    print(result_daily["data_csv"].split("\n")[:6])
