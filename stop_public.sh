#!/bin/bash

echo "=========================================="
echo "🛑 Parando Deploy Público"
echo "=========================================="

# Cores
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

# Ler informações do deploy
if [ -f /tmp/deploy_info.txt ]; then
    source /tmp/deploy_info.txt
    echo ""
    echo "📋 Informações do deploy:"
    echo "   Deployed at: $DEPLOYED_AT"
    echo "   Public URL:  $PUBLIC_URL"
    echo ""
fi

# Parar API
echo "🛑 Parando API FastAPI..."
if [ -f /tmp/fastapi_public.pid ]; then
    API_PID=$(cat /tmp/fastapi_public.pid)
    if ps -p $API_PID > /dev/null 2>&1; then
        kill $API_PID 2>/dev/null
        sleep 2
        if ps -p $API_PID > /dev/null 2>&1; then
            kill -9 $API_PID 2>/dev/null
        fi
        echo -e "${GREEN}✅ API parada${NC}"
    else
        echo "   API já estava parada"
    fi
    rm /tmp/fastapi_public.pid
else
    # Tentar parar por nome
    pkill -f "python.*main.py" 2>/dev/null && echo -e "${GREEN}✅ API parada${NC}" || echo "   API já estava parada"
fi

# Parar ngrok
echo "🛑 Parando ngrok..."
if [ -f /tmp/ngrok.pid ]; then
    NGROK_PID=$(cat /tmp/ngrok.pid)
    if ps -p $NGROK_PID > /dev/null 2>&1; then
        kill $NGROK_PID 2>/dev/null
        sleep 1
        if ps -p $NGROK_PID > /dev/null 2>&1; then
            kill -9 $NGROK_PID 2>/dev/null
        fi
        echo -e "${GREEN}✅ Ngrok parado${NC}"
    else
        echo "   Ngrok já estava parado"
    fi
    rm /tmp/ngrok.pid
else
    # Tentar parar por nome
    pkill -f "ngrok" 2>/dev/null && echo -e "${GREEN}✅ Ngrok parado${NC}" || echo "   Ngrok já estava parado"
fi

# Limpar arquivos temporários
echo ""
echo "🧹 Limpando arquivos temporários..."
rm -f /tmp/deploy_info.txt
rm -f /tmp/fastapi_public.log
rm -f /tmp/ngrok.log
echo -e "${GREEN}✅ Limpeza concluída${NC}"

echo ""
echo "=========================================="
echo -e "${GREEN}✅ Deploy público encerrado!${NC}"
echo "=========================================="
echo ""
