# 🚀 AWS Lambda Deployment Guide - Air Quality API

## 📋 Índice
- [Visão Geral](#visão-geral)
- [Pré-requisitos](#pré-requisitos)
- [Configuração Inicial](#configuração-inicial)
- [Deploy Rápido](#deploy-rápido)
- [Deploy Detalhado](#deploy-detalhado)
- [Gerenciamento de Credenciais](#gerenciamento-de-credenciais)
- [Monitoramento](#monitoramento)
- [Troubleshooting](#troubleshooting)
- [Custos Estimados](#custos-estimados)

---

## 🌟 Visão Geral

Esta API será deployada na AWS como uma **Lambda Function** serverless, oferecendo:

- ✅ **Escalabilidade automática** - Lambda escala automaticamente
- ✅ **Custo otimizado** - Paga apenas pelo uso
- ✅ **Alta disponibilidade** - 99.99% de SLA
- ✅ **Segurança** - Credenciais protegidas com Secrets Manager
- ✅ **Sem servidor** - Não precisa gerenciar infraestrutura
- ❌ **Não precisa de ngrok** - API Gateway expõe a API publicamente

### Arquitetura

```
Internet → API Gateway → Lambda Function → APIs Externas
                ↓
         CloudWatch Logs
                ↓
         Secrets Manager
```

---

## 📦 Pré-requisitos

### 1. Ferramentas Necessárias

```bash
# AWS CLI (versão 2+)
aws --version

# Terraform (versão 1.5+)
terraform --version

# Python (3.11+)
python3 --version

# pip
pip3 --version
```

### 2. Instalação das Ferramentas

#### AWS CLI
```bash
# macOS
brew install awscli

# Linux
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Windows
# Download: https://aws.amazon.com/cli/
```

#### Terraform
```bash
# macOS
brew install terraform

# Linux
wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install terraform

# Windows
# Download: https://www.terraform.io/downloads
```

### 3. Configuração AWS

```bash
# Configure suas credenciais AWS
aws configure

# Você precisará:
# - AWS Access Key ID
# - AWS Secret Access Key
# - Default region: us-west-2
# - Default output format: json
```

---

## ⚡ Deploy Rápido (5 minutos)

```bash
# 1. Configure as credenciais da API
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
nano terraform/terraform.tfvars  # Edite com suas credenciais

# 2. Execute o deploy
./deploy.sh apply

# 3. Teste a API
./deploy.sh test
```

---

## 📝 Deploy Detalhado

### Passo 1: Clonar/Preparar o Projeto

```bash
cd /home/alvaro/Downloads/api_project
ls -la  # Verifique os arquivos
```

### Passo 2: Configurar Credenciais

Crie o arquivo `terraform/terraform.tfvars`:

```hcl
# Credenciais NASA Earthdata
nasa_earthdata_username = "RSON"
nasa_earthdata_password = "aHag7EbfcN4rpng."

# Outras APIs (obtenha suas próprias chaves)
openaq_api_key     = "sua-chave-openaq"
nasa_firms_api_key = "sua-chave-firms"

# Configuração AWS
aws_region   = "us-west-2"
project_name = "airquality-api"
environment  = "prod"

# Lambda
lambda_timeout = 300   # 5 minutos
lambda_memory  = 1024  # 1 GB
```

### Passo 3: Inicializar Terraform

```bash
cd terraform
terraform init
```

### Passo 4: Planejar Deploy

```bash
# Ver o que será criado
terraform plan

# Ou usar o script
cd ..
./deploy.sh plan
```

### Passo 5: Executar Deploy

```bash
# Deploy com confirmação
terraform apply

# Ou deploy automático
terraform apply -auto-approve

# Ou usar o script
./deploy.sh apply
```

### Passo 6: Obter URL da API

```bash
# Após o deploy, obtenha a URL
terraform output api_gateway_url

# Exemplo de saída:
# https://abc123.execute-api.us-west-2.amazonaws.com/prod/
```

---

## 🔐 Gerenciamento de Credenciais

### Opção 1: Secrets Manager (Recomendado)

As credenciais são armazenadas de forma segura no AWS Secrets Manager:

```bash
# Ver secret criado
aws secretsmanager describe-secret \
  --secret-id airquality-api-credentials \
  --region us-west-2

# Atualizar uma credencial
aws secretsmanager put-secret-value \
  --secret-id airquality-api-credentials \
  --secret-string '{"NASA_EARTHDATA_USERNAME":"novo-user"}' \
  --region us-west-2
```

### Opção 2: Variáveis de Ambiente

Alternativamente, defina variáveis de ambiente:

```bash
export TF_VAR_nasa_earthdata_username="RSON"
export TF_VAR_nasa_earthdata_password="aHag7EbfcN4rpng."
terraform apply
```

---

## 📊 Monitoramento

### CloudWatch Logs

```bash
# Ver logs em tempo real
./deploy.sh logs

# Ou manualmente
aws logs tail /aws/lambda/airquality-api --follow --region us-west-2
```

### CloudWatch Metrics

Acesse o console AWS:
1. CloudWatch → Metrics → Lambda
2. Selecione sua função
3. Monitore: Invocations, Errors, Duration, Throttles

### Alarmes Configurados

- **Errors**: Alerta se > 10 erros em 2 minutos
- **Throttles**: Alerta se > 5 throttles em 2 minutos

---

## 🧪 Testando a API

### Teste Básico

```bash
# URL base
API_URL="https://seu-id.execute-api.us-west-2.amazonaws.com/prod"

# Teste root
curl $API_URL

# Teste health
curl $API_URL/health

# Teste função principal
curl -X POST $API_URL/api/respiratory-risk \
  -H "Content-Type: application/json" \
  -d '{"latitude": 34.0522, "longitude": -118.2437}'
```

### Teste Completo

```python
import requests
import json

API_URL = "https://seu-id.execute-api.us-west-2.amazonaws.com/prod"

# Teste todas as rotas
endpoints = [
    "/",
    "/health",
    "/api/respiratory-risk",
    "/api/meteorological-panel",
    "/api/clean-air-window",
    "/api/allergen-conditions",
    "/api/regional-hotspot-alert"
]

location = {"latitude": 34.0522, "longitude": -118.2437}

for endpoint in endpoints:
    if endpoint in ["/", "/health"]:
        response = requests.get(f"{API_URL}{endpoint}")
    else:
        response = requests.post(f"{API_URL}{endpoint}", json=location)

    print(f"{endpoint}: {response.status_code}")
```

---

## 🔄 Atualizações

### Atualizar Código

```bash
# Após mudanças no código Python
./deploy.sh update

# Ou manualmente
cd terraform
terraform apply -target=aws_lambda_function.api
```

### Atualizar Dependências

```bash
# Edite requirements.txt, então:
./deploy.sh apply
```

---

## 🐛 Troubleshooting

### Problema: Timeout na Lambda

```bash
# Aumentar timeout em terraform/terraform.tfvars
lambda_timeout = 900  # 15 minutos

# Redeployar
terraform apply
```

### Problema: Erro de Memória

```bash
# Aumentar memória em terraform/terraform.tfvars
lambda_memory = 2048  # 2 GB

# Redeployar
terraform apply
```

### Problema: Cold Start Lento

```bash
# Ativar warm-up em terraform/terraform.tfvars
enable_warmup = true

# Redeployar
terraform apply
```

### Debug Detalhado

```bash
# Ativar debug em terraform/terraform.tfvars
debug_mode = "true"

# Ver logs detalhados
aws logs tail /aws/lambda/airquality-api --follow
```

---

## 💰 Custos Estimados

### Lambda
- **Requisições**: $0.20 por 1M requisições
- **Duração**: $0.00001667 por GB-segundo
- **Estimativa mensal**: ~$10-50 para uso moderado

### API Gateway
- **Requisições**: $1.00 por 1M requisições
- **Estimativa mensal**: ~$1-5 para uso moderado

### Secrets Manager
- **Secret**: $0.40 por secret/mês
- **API calls**: $0.05 por 10K calls

### CloudWatch
- **Logs**: $0.50 por GB ingerido
- **Estimativa mensal**: ~$5-10

### **Total Estimado: $20-70/mês** para uso moderado

---

## 🗑️ Limpeza/Destruir

```bash
# Destruir toda a infraestrutura
./deploy.sh destroy

# Ou manualmente
cd terraform
terraform destroy
```

---

## 📚 Recursos Adicionais

### Documentação AWS
- [AWS Lambda](https://docs.aws.amazon.com/lambda/)
- [API Gateway](https://docs.aws.amazon.com/apigateway/)
- [Secrets Manager](https://docs.aws.amazon.com/secretsmanager/)

### Terraform
- [AWS Provider](https://registry.terraform.io/providers/hashicorp/aws/)
- [Lambda Resources](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lambda_function)

### FastAPI com Lambda
- [Mangum](https://github.com/jordaneremieff/mangum)
- [FastAPI on AWS](https://fastapi.tiangolo.com/deployment/aws-lambda/)

---

## ✅ Checklist de Deploy

- [ ] AWS CLI configurado
- [ ] Terraform instalado
- [ ] Credenciais configuradas em `terraform/terraform.tfvars`
- [ ] Deploy executado com `./deploy.sh apply`
- [ ] URL da API obtida e testada
- [ ] Logs verificados no CloudWatch
- [ ] Documentação da API acessível em `/docs`

---

## 🆘 Suporte

Em caso de problemas:

1. Verifique os logs: `./deploy.sh logs`
2. Teste a API: `./deploy.sh test`
3. Verifique o status no Console AWS
4. Revise as configurações em `terraform/terraform.tfvars`

---

## 🎉 Conclusão

Sua API está agora rodando de forma **serverless** na AWS com:

- ✅ Alta disponibilidade
- ✅ Escalabilidade automática
- ✅ Segurança otimizada
- ✅ Monitoramento completo
- ✅ Custo otimizado

**URL da API**: Disponível após o deploy
**Documentação**: `{API_URL}/docs`

**Nota**: Não é necessário ngrok pois o API Gateway já expõe a API publicamente com HTTPS.