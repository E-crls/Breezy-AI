#!/bin/bash

echo "=========================================="
echo "🌐 Deploy Público da API com Ngrok"
echo "=========================================="

# Configurações
NGROK_TOKEN="2mcVDileSUqPFMS6nw0d3mzJ1pK_4J38WivsGmhdrRkKDUURj"
API_PORT=8000
PROJECT_DIR="/mnt/d/api_project_COMPLETE_WITH_NGROK/api_project"

# Cores
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo ""
echo "📋 Verificando dependências..."

# Verificar se ngrok está instalado
if ! command -v ngrok &> /dev/null; then
    echo -e "${YELLOW}⚠️  Ngrok não encontrado. Instalando...${NC}"
    
    # Para Windows/WSL - download direto para pasta local
    NGROK_URL="https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-amd64.tgz"
    
    # Download e instalação local
    cd /tmp
    curl -L -o ngrok.tgz $NGROK_URL
    tar xzf ngrok.tgz
    mkdir -p ~/.local/bin
    mv ngrok ~/.local/bin/
    export PATH="$HOME/.local/bin:$PATH"
    rm ngrok.tgz
    
    echo -e "${GREEN}✅ Ngrok instalado com sucesso!${NC}"
else
    echo -e "${GREEN}✅ Ngrok já instalado${NC}"
fi

# Configurar authtoken
echo ""
echo "🔑 Configurando authtoken do ngrok..."
export PATH="$HOME/.local/bin:$PATH"
ngrok config add-authtoken $NGROK_TOKEN
echo -e "${GREEN}✅ Authtoken configurado${NC}"

# Parar processos existentes
echo ""
echo "🛑 Parando processos existentes..."
pkill -f "python.*main.py" 2>/dev/null || true
pkill -f "ngrok" 2>/dev/null || true
sleep 2
echo -e "${GREEN}✅ Processos anteriores encerrados${NC}"

# Iniciar API
echo ""
echo "🚀 Iniciando API FastAPI..."
cd $PROJECT_DIR
nohup python3 main.py > /tmp/fastapi_public.log 2>&1 &
API_PID=$!
echo $API_PID > /tmp/fastapi_public.pid
sleep 5

# Verificar se API está rodando
if ps -p $API_PID > /dev/null; then
    echo -e "${GREEN}✅ API iniciada (PID: $API_PID)${NC}"
else
    echo -e "${RED}❌ Erro ao iniciar API${NC}"
    cat /tmp/fastapi_public.log
    exit 1
fi

# Testar API localmente
echo ""
echo "🧪 Testando API localmente..."
sleep 2
if curl -s http://localhost:$API_PORT/health > /dev/null; then
    echo -e "${GREEN}✅ API respondendo corretamente${NC}"
else
    echo -e "${RED}❌ API não está respondendo${NC}"
    exit 1
fi

# Iniciar ngrok
echo ""
echo "🌐 Iniciando ngrok..."
export PATH="$HOME/.local/bin:$PATH"
nohup ngrok http $API_PORT --log=stdout > /tmp/ngrok.log 2>&1 &
NGROK_PID=$!
echo $NGROK_PID > /tmp/ngrok.pid
sleep 3

# Verificar se ngrok está rodando
if ps -p $NGROK_PID > /dev/null; then
    echo -e "${GREEN}✅ Ngrok iniciado (PID: $NGROK_PID)${NC}"
else
    echo -e "${RED}❌ Erro ao iniciar ngrok${NC}"
    cat /tmp/ngrok.log
    exit 1
fi

# Obter URL pública
echo ""
echo "🔍 Obtendo URL pública..."
sleep 3

# Tentar obter URL da API do ngrok
PUBLIC_URL=$(curl -s http://localhost:4040/api/tunnels | grep -o '"public_url":"https://[^"]*' | grep -o 'https://[^"]*' | head -1)

if [ -z "$PUBLIC_URL" ]; then
    echo -e "${YELLOW}⚠️  Tentando método alternativo...${NC}"
    sleep 2
    PUBLIC_URL=$(curl -s http://localhost:4040/api/tunnels | python3 -c "import sys, json; print(json.load(sys.stdin)['tunnels'][0]['public_url'])" 2>/dev/null)
fi

# Exibir resultado
echo ""
echo "=========================================="
echo -e "${GREEN}✅ DEPLOY PÚBLICO CONCLUÍDO!${NC}"
echo "=========================================="
echo ""
echo "📍 URLs de Acesso:"
echo "   Local:   http://localhost:$API_PORT"
echo "   Público: $PUBLIC_URL"
echo ""
echo "📚 Documentação:"
echo "   Swagger: $PUBLIC_URL/docs"
echo "   ReDoc:   $PUBLIC_URL/redoc"
echo ""
echo "📊 Status:"
echo "   API PID:    $API_PID"
echo "   Ngrok PID:  $NGROK_PID"
echo ""
echo "📋 Logs:"
echo "   API:   tail -f /tmp/fastapi_public.log"
echo "   Ngrok: tail -f /tmp/ngrok.log"
echo ""
echo "🛑 Para parar:"
echo "   ./stop_public.sh"
echo ""
echo "=========================================="

# Salvar informações
cat > /tmp/deploy_info.txt <<EOF
API_PID=$API_PID
NGROK_PID=$NGROK_PID
PUBLIC_URL=$PUBLIC_URL
DEPLOYED_AT=$(date)
EOF

echo ""
echo -e "${GREEN}🎉 Sua API está pública e acessível de qualquer lugar!${NC}"
echo ""
