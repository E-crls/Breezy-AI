"""
FastAPI Application Example
Implementação completa com as 5 rotas API
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any
import sys
import os

# Adicionar diretórios ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "api_functions"))

from all_api_functions import (
    get_personal_respiratory_risk,
    get_meteorological_panel,
    get_clean_air_window,
    get_allergen_conditions,
    get_regional_hotspot_alert
)

# ============================================================================
# CONFIGURAÇÃO DO APP
# ============================================================================

app = FastAPI(
    title="Air Quality & Weather API",
    description="API para análise de qualidade do ar e condições meteorológicas",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção, especificar origens permitidas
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
# ROTAS API
# ============================================================================

@app.get("/")
async def root():
    """Endpoint raiz com informações da API"""
    return {
        "message": "Air Quality & Weather API",
        "version": "1.0.0",
        "endpoints": {
            "respiratory_risk": "/api/respiratory-risk",
            "meteorological_panel": "/api/meteorological-panel",
            "clean_air_window": "/api/clean-air-window",
            "allergen_conditions": "/api/allergen-conditions",
            "regional_hotspot_alert": "/api/regional-hotspot-alert"
        }
    }


@app.post("/api/respiratory-risk", 
          summary="Personal Respiratory Risk Index",
          description="Calcula índice de risco respiratório (0-10) combinando AQI + meteorologia")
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
          description="Retorna dados meteorológicos atuais + tendência 24h")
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
          description="Analisa próximas 24h e retorna melhores horários para atividades externas")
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
          description="Estima níveis de pólen e mofo baseado em meteorologia")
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
          description="Detecta manchas de O3/NO2 e alerta se vento traz para usuário")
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


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "1.0.0"}


# ============================================================================
# EXECUTAR APP
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    print("="*80)
    print("🚀 Iniciando Air Quality & Weather API")
    print("="*80)
    print("📍 URL: http://localhost:8000")
    print("📚 Docs: http://localhost:8000/docs")
    print("📋 ReDoc: http://localhost:8000/redoc")
    print("="*80)
    
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        log_level="info"
    )
