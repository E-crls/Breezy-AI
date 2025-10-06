#!/bin/bash

echo "=========================================="
echo "📊 Status do Deploy Público"
echo "=========================================="

# Cores
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Verificar se há deploy ativo
if [ ! -f /tmp/deploy_info.txt ]; then
    echo ""
    echo -e "${YELLOW}⚠️  Nenhum deploy público ativo${NC}"
    echo ""
    echo "Para iniciar: ./deploy_public.sh"
    echo ""
    exit 0
fi

# Ler informações
source /tmp/deploy_info.txt

echo ""
echo "📋 Informações do Deploy:"
echo "   Iniciado em: $DEPLOYED_AT"
echo "   URL Pública: $PUBLIC_URL"
echo ""

# Verificar API
echo "🔍 Verificando API..."
if ps -p $API_PID > /dev/null 2>&1; then
    echo -e "   ${GREEN}✅ API rodando (PID: $API_PID)${NC}"
    
    # Testar API
    if curl -s http://localhost:8000/health > /dev/null; then
        echo -e "   ${GREEN}✅ API respondendo${NC}"
    else
        echo -e "   ${RED}❌ API não está respondendo${NC}"
    fi
else
    echo -e "   ${RED}❌ API não está rodando${NC}"
fi

# Verificar ngrok
echo ""
echo "🔍 Verificando ngrok..."
if ps -p $NGROK_PID > /dev/null 2>&1; then
    echo -e "   ${GREEN}✅ Ngrok rodando (PID: $NGROK_PID)${NC}"
    
    # Obter URL atual
    CURRENT_URL=$(curl -s http://localhost:4040/api/tunnels | grep -o '"public_url":"https://[^"]*' | grep -o 'https://[^"]*' | head -1)
    if [ ! -z "$CURRENT_URL" ]; then
        echo -e "   ${GREEN}✅ Túnel ativo: $CURRENT_URL${NC}"
    else
        echo -e "   ${YELLOW}⚠️  Não foi possível obter URL${NC}"
    fi
else
    echo -e "   ${RED}❌ Ngrok não está rodando${NC}"
fi

# Estatísticas de uso
echo ""
echo "📊 Estatísticas:"
if curl -s http://localhost:4040/api/requests/http > /dev/null 2>&1; then
    REQUESTS=$(curl -s http://localhost:4040/api/requests/http | python3 -c "import sys, json; print(len(json.load(sys.stdin)['requests']))" 2>/dev/null || echo "N/A")
    echo "   Requisições: $REQUESTS"
fi

# Links úteis
echo ""
echo "🔗 Links de Acesso:"
echo "   API Docs:      $PUBLIC_URL/docs"
echo "   API ReDoc:     $PUBLIC_URL/redoc"
echo "   Ngrok Dashboard: http://localhost:4040"
echo ""

# Comandos úteis
echo "📋 Comandos Úteis:"
echo "   Ver logs API:   tail -f /tmp/fastapi_public.log"
echo "   Ver logs Ngrok: tail -f /tmp/ngrok.log"
echo "   Parar deploy:   ./stop_public.sh"
echo ""

echo "=========================================="
