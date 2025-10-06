"""
FastAPI Application - Air Quality & Weather API
Rotas públicas para todas as funções implementadas
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
import sys
import os

# Adicionar diretórios ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "api_functions"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "core"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "NO2"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "O3"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "Temperature2m"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "Humidity"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "Wind2m"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "Precipitation"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "Pressure"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "FIRMS"))

# Importar funções API
from all_api_functions import (
    get_personal_respiratory_risk,
    get_meteorological_panel,
    get_clean_air_window,
    get_allergen_conditions,
    get_regional_hotspot_alert
)

# Importar serviços individuais
from no2_services import (
    get_current_no2_tropospheric_hourly,
    get_current_no2_ground_corrected,
    get_current_no2_daily_ground_corrected
)

from o3_services import (
    get_current_o3_tropospheric_hourly,
    get_current_o3_ground_hourly,
    get_current_o3_ground_daily
)

from temperature_service import get_current_t2m
from humidity_service import get_current_humidity
from wind_service import get_current_wind_speed_10m
from wind_direction import get_current_wind_direction_10m
from precipitation_service import get_current_precipitation
from pressure_service import get_current_surface_pressure
from fire_service import get_fires_in_region

# ============================================================================
# CONFIGURAÇÃO DO APP
# ============================================================================

app = FastAPI(
    title="Air Quality & Weather API",
    description="API completa para análise de qualidade do ar e condições meteorológicas com conversão científica rigorosa",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# MODELOS PYDANTIC
# ============================================================================

class LocationRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90, description="Latitude (-90 a 90)")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude (-180 a 180)")
    
    class Config:
        schema_extra = {
            "example": {
                "latitude": 34.0522,
                "longitude": -118.2437
            }
        }


# ============================================================================
# ROTAS PRINCIPAIS - FUNÇÕES API COMPOSTAS
# ============================================================================

@app.get("/")
async def root():
    """Endpoint raiz com informações da API"""
    return {
        "message": "Air Quality & Weather API v2.0.0 - Scientific Conversion",
        "version": "2.0.0",
        "features": [
            "Conversão científica rigorosa NO₂ (DU → ppb → μg/m³)",
            "Integração NASA POWER para temperatura",
            "5 funções API compostas",
            "11 serviços de dados individuais"
        ],
        "endpoints": {
            "composed_functions": {
                "respiratory_risk": "/api/respiratory-risk",
                "meteorological_panel": "/api/meteorological-panel",
                "clean_air_window": "/api/clean-air-window",
                "allergen_conditions": "/api/allergen-conditions",
                "regional_hotspot_alert": "/api/regional-hotspot-alert"
            },
            "individual_services": {
                "no2_tropospheric": "/api/no2/tropospheric",
                "no2_ground_hourly": "/api/no2/ground/hourly",
                "no2_ground_daily": "/api/no2/ground/daily",
                "o3_tropospheric": "/api/o3/tropospheric",
                "o3_ground_hourly": "/api/o3/ground/hourly",
                "o3_ground_daily": "/api/o3/ground/daily",
                "temperature": "/api/temperature",
                "humidity": "/api/humidity",
                "wind_speed": "/api/wind/speed",
                "wind_direction": "/api/wind/direction",
                "precipitation": "/api/precipitation",
                "pressure": "/api/pressure",
                "fires": "/api/fires"
            }
        }
    }


@app.post("/api/respiratory-risk", 
          summary="Personal Respiratory Risk Index",
          description="Calcula índice de risco respiratório (0-10) combinando AQI + meteorologia",
          tags=["Funções Compostas"])
async def respiratory_risk(location: LocationRequest) -> Dict[str, Any]:
    """
    Retorna índice de risco respiratório pessoal
    
    - **risk_index**: Índice de 0 a 10
    - **risk_level_text**: Descrição do nível de risco
    - **recommendation**: Recomendação personalizada
    - **contributing_factors**: Fatores que contribuem para o risco
    """
    try:
        result = get_personal_respiratory_risk(
            location.latitude, 
            location.longitude
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Erro ao calcular risco respiratório: {str(e)}"
        )


@app.post("/api/meteorological-panel",
          summary="Meteorological Panel",
          description="Retorna dados meteorológicos atuais + tendência 24h",
          tags=["Funções Compostas"])
async def meteorological_panel(location: LocationRequest) -> Dict[str, Any]:
    """
    Retorna painel meteorológico completo
    
    - **temperature**: Dados de temperatura (atual + tendência)
    - **humidity**: Dados de umidade (atual + tendência)
    - **wind**: Dados de vento (velocidade, direção + tendência)
    """
    try:
        result = get_meteorological_panel(
            location.latitude, 
            location.longitude
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Erro ao obter dados meteorológicos: {str(e)}"
        )


@app.post("/api/clean-air-window",
          summary="Clean Air Window",
          description="Analisa próximas 24h e retorna melhores horários para atividades externas",
          tags=["Funções Compostas"])
async def clean_air_window(location: LocationRequest) -> Dict[str, Any]:
    """
    Retorna janelas de ar limpo nas próximas 24h
    
    - **main_recommendation**: Melhor horário recomendado
    - **safe_windows**: Lista de janelas seguras
    - **risk_forecast_24h**: Previsão de risco hora a hora
    """
    try:
        result = get_clean_air_window(
            location.latitude, 
            location.longitude
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Erro ao calcular janelas de ar limpo: {str(e)}"
        )


@app.post("/api/allergen-conditions",
          summary="Allergen Conditions",
          description="Estima níveis de pólen e mofo baseado em meteorologia",
          tags=["Funções Compostas"])
async def allergen_conditions(location: LocationRequest) -> Dict[str, Any]:
    """
    Retorna condições de alérgenos
    
    - **pollen**: Nível de pólen (texto + valor 0-10)
    - **mold**: Nível de mofo (texto + valor 0-10)
    - **current_factors_tags**: Tags de fatores ambientais
    - **environmental_conditions**: Condições meteorológicas
    """
    try:
        result = get_allergen_conditions(
            location.latitude, 
            location.longitude
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Erro ao calcular condições de alérgenos: {str(e)}"
        )


@app.post("/api/regional-hotspot-alert",
          summary="Regional Hotspot Alert",
          description="Detecta manchas de O3/NO2 e alerta se vento traz para usuário",
          tags=["Funções Compostas"])
async def regional_hotspot_alert(location: LocationRequest) -> Dict[str, Any]:
    """
    Retorna alertas de manchas regionais de poluição
    
    - **alert_card_data**: Dados do alerta (poluente, nível, concentração, etc.)
    - **map_layers_data**: Dados para visualização em mapa (hotspots, vetores de vento)
    """
    try:
        result = get_regional_hotspot_alert(
            location.latitude, 
            location.longitude
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Erro ao detectar hotspots regionais: {str(e)}"
        )


# ============================================================================
# ROTAS INDIVIDUAIS - NO2
# ============================================================================

@app.get("/api/no2/tropospheric",
         summary="NO₂ Troposférico (TEMPO)",
         description="Retorna NO₂ troposférico com conversão científica rigorosa",
         tags=["NO₂"])
async def no2_tropospheric(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna valor atual de NO₂ troposférico do TEMPO (conversão científica)"""
    try:
        value = get_current_no2_tropospheric_hourly(latitude, longitude)
        return {
            "latitude": latitude,
            "longitude": longitude,
            "no2_tropospheric_ug_m3": value,
            "unit": "μg/m³",
            "source": "TEMPO (NASA)",
            "conversion_method": "DU_rigorous",
            "note": "Conversão científica rigorosa com temperatura NASA POWER"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/no2/ground/hourly",
         summary="NO₂ Terrestre Horário",
         description="Retorna NO₂ terrestre corrigido (TEMPO + OpenAQ) - 1000 pontos",
         tags=["NO₂"])
async def no2_ground_hourly(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna NO₂ terrestre horário com correção científica"""
    try:
        result = get_current_no2_ground_corrected(latitude, longitude)
        # Convert DataFrame to list of dicts for JSON serialization
        if 'historical_data' in result and hasattr(result['historical_data'], 'to_dict'):
            result['historical_data'] = result['historical_data'].to_dict(orient='records')
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/no2/ground/daily",
         summary="NO₂ Terrestre Diário",
         description="Retorna NO₂ terrestre médias diárias - 40 dias",
         tags=["NO₂"])
async def no2_ground_daily(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna NO₂ terrestre médias diárias"""
    try:
        result = get_current_no2_daily_ground_corrected(latitude, longitude)
        # Convert DataFrame to list of dicts for JSON serialization
        if 'historical_data' in result and hasattr(result['historical_data'], 'to_dict'):
            result['historical_data'] = result['historical_data'].to_dict(orient='records')
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ROTAS INDIVIDUAIS - O3
# ============================================================================

@app.get("/api/o3/tropospheric",
         summary="O₃ Troposférico (TEMPO)",
         description="Retorna O₃ troposférico com conversão científica",
         tags=["O₃"])
async def o3_tropospheric(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna valor atual de O₃ troposférico do TEMPO"""
    try:
        value = get_current_o3_tropospheric_hourly(latitude, longitude)
        return {
            "latitude": latitude,
            "longitude": longitude,
            "o3_tropospheric_ug_m3": value,
            "unit": "μg/m³",
            "source": "TEMPO (NASA)",
            "conversion_method": "scientific"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/o3/ground/hourly",
         summary="O₃ Terrestre Horário",
         description="Retorna O₃ terrestre (OpenAQ) - 1000 pontos",
         tags=["O₃"])
async def o3_ground_hourly(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna O₃ terrestre horário"""
    try:
        result = get_current_o3_ground_hourly(latitude, longitude)
        # Convert DataFrame to list of dicts for JSON serialization
        if 'historical_data' in result and hasattr(result['historical_data'], 'to_dict'):
            result['historical_data'] = result['historical_data'].to_dict(orient='records')
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/o3/ground/daily",
         summary="O₃ Terrestre Diário",
         description="Retorna O₃ terrestre médias diárias - 44 dias",
         tags=["O₃"])
async def o3_ground_daily(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna O₃ terrestre médias diárias"""
    try:
        result = get_current_o3_ground_daily(latitude, longitude)
        # Convert DataFrame to list of dicts for JSON serialization
        if 'historical_data' in result and hasattr(result['historical_data'], 'to_dict'):
            result['historical_data'] = result['historical_data'].to_dict(orient='records')
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ROTAS INDIVIDUAIS - METEOROLOGIA
# ============================================================================

@app.get("/api/temperature",
         summary="Temperatura",
         description="Retorna temperatura atual (NASA POWER)",
         tags=["Meteorologia"])
async def temperature(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna temperatura atual"""
    try:
        value = get_current_t2m(latitude, longitude)
        return {
            "latitude": latitude,
            "longitude": longitude,
            "temperature_celsius": value,
            "unit": "°C",
            "source": "NASA POWER"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/humidity",
         summary="Umidade",
         description="Retorna umidade relativa atual (NASA POWER)",
         tags=["Meteorologia"])
async def humidity(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna umidade relativa atual"""
    try:
        result = get_current_humidity(latitude, longitude)
        return {
            "latitude": latitude,
            "longitude": longitude,
            "humidity_percent": result.get('relative_humidity_percent', result.get('current_value', 0)),
            "unit": "%",
            "source": "NASA POWER",
            "full_data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/wind/speed",
         summary="Velocidade do Vento",
         description="Retorna velocidade do vento atual (NASA POWER)",
         tags=["Meteorologia"])
async def wind_speed(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna velocidade do vento atual"""
    try:
        value = get_current_wind_speed_10m(latitude, longitude)
        return {
            "latitude": latitude,
            "longitude": longitude,
            "wind_speed_ms": value,
            "unit": "m/s",
            "source": "NASA POWER"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/wind/direction",
         summary="Direção do Vento",
         description="Retorna direção do vento atual (NASA POWER)",
         tags=["Meteorologia"])
async def wind_direction(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna direção do vento atual"""
    try:
        value = get_current_wind_direction_10m(latitude, longitude)
        return {
            "latitude": latitude,
            "longitude": longitude,
            "wind_direction_degrees": value,
            "unit": "degrees",
            "source": "NASA POWER"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/precipitation",
         summary="Precipitação",
         description="Retorna precipitação atual (NASA POWER)",
         tags=["Meteorologia"])
async def precipitation(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna precipitação atual"""
    try:
        value = get_current_precipitation(latitude, longitude)
        return {
            "latitude": latitude,
            "longitude": longitude,
            "precipitation_mm": value,
            "unit": "mm",
            "source": "NASA POWER"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/pressure",
         summary="Pressão Atmosférica",
         description="Retorna pressão atmosférica atual (NASA POWER)",
         tags=["Meteorologia"])
async def pressure(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180)
) -> Dict[str, Any]:
    """Retorna pressão atmosférica atual"""
    try:
        value = get_current_surface_pressure(latitude, longitude)
        return {
            "latitude": latitude,
            "longitude": longitude,
            "pressure_kpa": value,
            "unit": "kPa",
            "source": "NASA POWER"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ROTAS INDIVIDUAIS - INCÊNDIOS
# ============================================================================

@app.get("/api/fires",
         summary="Incêndios Regionais",
         description="Retorna resumo de incêndios na região (NASA FIRMS)",
         tags=["Incêndios"])
async def fires(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(100, ge=1, le=500, description="Raio de busca em km")
) -> Dict[str, Any]:
    """Retorna resumo de incêndios na região"""
    try:
        result = get_fires_in_region(latitude, longitude, radius_km)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "2.0.0",
        "features": {
            "scientific_conversion": True,
            "nasa_power_integration": True,
            "tempo_data": True,
            "openaq_data": True
        }
    }


# ============================================================================
# EXECUTAR APP
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    print("=" * 80)
    print("🚀 Air Quality & Weather API v2.0.0")
    print("=" * 80)
    print("✅ Conversão científica rigorosa NO₂")
    print("✅ Integração NASA POWER para temperatura")
    print("✅ 5 funções API compostas")
    print("✅ 13 rotas de serviços individuais")
    print("✅ SEM TIMEOUT - Rotas podem demorar o quanto for necessário")
    print("=" * 80)
    print("📍 URL: http://localhost:8000")
    print("📚 Docs: http://localhost:8000/docs")
    print("📋 ReDoc: http://localhost:8000/redoc")
    print("=" * 80)
    
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        log_level="info",
        timeout_keep_alive=0,  # Sem timeout
        timeout_graceful_shutdown=None  # Sem timeout no shutdown
    )
