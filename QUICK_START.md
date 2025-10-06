# 🚀 Quick Start Guide

## Início Rápido em 3 Passos

### 1️⃣ Testar as Funções API

```bash
cd api_project/api_functions
python3.11 all_api_functions.py
```

Isso testará todas as 5 funções API com dados de Los Angeles.

---

### 2️⃣ Executar o Servidor FastAPI

```bash
# Instalar FastAPI (se necessário)
pip install fastapi uvicorn

# Executar servidor
cd api_project
python3.11 fastapi_app_example.py
```

Acesse:
- **API**: http://localhost:8000
- **Documentação Interativa**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

### 3️⃣ Testar as Rotas

#### Usando cURL:

```bash
# Teste 1: Respiratory Risk
curl -X POST "http://localhost:8000/api/respiratory-risk" \
  -H "Content-Type: application/json" \
  -d '{"latitude": 34.0522, "longitude": -118.2437}'

# Teste 2: Meteorological Panel
curl -X POST "http://localhost:8000/api/meteorological-panel" \
  -H "Content-Type: application/json" \
  -d '{"latitude": 34.0522, "longitude": -118.2437}'

# Teste 3: Clean Air Window
curl -X POST "http://localhost:8000/api/clean-air-window" \
  -H "Content-Type: application/json" \
  -d '{"latitude": 34.0522, "longitude": -118.2437}'

# Teste 4: Allergen Conditions
curl -X POST "http://localhost:8000/api/allergen-conditions" \
  -H "Content-Type: application/json" \
  -d '{"latitude": 34.0522, "longitude": -118.2437}'

# Teste 5: Regional Hotspot Alert
curl -X POST "http://localhost:8000/api/regional-hotspot-alert" \
  -H "Content-Type: application/json" \
  -d '{"latitude": 34.0522, "longitude": -118.2437}'
```

#### Usando Python:

```python
import requests

url = "http://localhost:8000/api/respiratory-risk"
data = {"latitude": 34.0522, "longitude": -118.2437}

response = requests.post(url, json=data)
print(response.json())
```

---

## 📦 Estrutura das 5 Funções

### Função 1: Personal Respiratory Risk
**Endpoint:** `/api/respiratory-risk`

```json
{
  "risk_index": 3.5,
  "risk_level_text": "Risco moderado",
  "recommendation": "Limite exposição prolongada",
  "contributing_factors": [...]
}
```

### Função 2: Meteorological Panel
**Endpoint:** `/api/meteorological-panel`

```json
{
  "temperature": {
    "current_value": 21.7,
    "unit": "°C",
    "description": "Temperatura agradável",
    "trend_24h": [...]
  },
  "humidity": {...},
  "wind": {...}
}
```

### Função 3: Clean Air Window
**Endpoint:** `/api/clean-air-window`

```json
{
  "main_recommendation": {
    "start_time": "13:00",
    "end_time": "15:00",
    "text": "O ar estará mais limpo entre 13:00 - 15:00"
  },
  "safe_windows": [...],
  "risk_forecast_24h": [...]
}
```

### Função 4: Allergen Conditions
**Endpoint:** `/api/allergen-conditions`

```json
{
  "pollen": {
    "level_text": "Alto",
    "level_value": 7.0
  },
  "mold": {
    "level_text": "Baixo",
    "level_value": 3.0
  },
  "current_factors_tags": [...],
  "environmental_conditions": {...}
}
```

### Função 5: Regional Hotspot Alert
**Endpoint:** `/api/regional-hotspot-alert`

```json
{
  "alert_card_data": {
    "is_alert_active": true,
    "pollutant_name": "Ozônio",
    "level_text": "Alto",
    "concentration": 150.5,
    "unit": "μg/m³",
    "description": "Concentração elevada de ozônio detectada",
    "hotspot_details": {...},
    "risk_timeline": {...}
  },
  "map_layers_data": {...}
}
```

---

## 🔧 Customização

### Adicionar Nova Rota

Edite `fastapi_app_example.py`:

```python
@app.post("/api/sua-nova-rota")
async def sua_nova_funcao(location: LocationRequest):
    # Sua lógica aqui
    return {"resultado": "sucesso"}
```

### Modificar Funções Existentes

Edite `api_functions/all_api_functions.py` e modifique as funções conforme necessário.

---

## 📚 Documentação Completa

- **README Principal**: `README_API_FUNCTIONS.md`
- **Resumo do Projeto**: `PROJECT_SUMMARY.md`
- **Este Guia**: `QUICK_START.md`

---

## ❓ Troubleshooting

### Problema: "FileNotFoundError: openaq_stations_usa.csv"
**Solução:** Certifique-se de que o arquivo CSV está nos diretórios O3/ e NO2/

### Problema: "ModuleNotFoundError"
**Solução:** Execute os scripts do diretório correto ou ajuste os `sys.path.insert()`

### Problema: "Connection timeout"
**Solução:** Verifique sua conexão com internet. As APIs externas podem estar lentas.

---

## ✅ Checklist de Deployment

- [ ] Testar todas as 5 funções localmente
- [ ] Executar servidor FastAPI e testar rotas
- [ ] Mover credenciais para variáveis de ambiente
- [ ] Implementar caching (Redis)
- [ ] Adicionar rate limiting
- [ ] Configurar logging
- [ ] Dockerizar aplicação
- [ ] Configurar CI/CD
- [ ] Deploy em produção (AWS/GCP/Azure)
- [ ] Configurar monitoramento

---

**Pronto! Seu projeto está completo e funcionando! 🎉**
