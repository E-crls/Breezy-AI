#!/bin/bash

echo "=========================================="
echo "🔄 Reiniciando Servidor FastAPI"
echo "=========================================="

# Encontrar e matar processos existentes
echo "🔍 Procurando processos existentes..."
PIDS=$(ps aux | grep "python.*main.py" | grep -v grep | awk '{print $2}')

if [ -n "$PIDS" ]; then
    echo "🛑 Matando processos: $PIDS"
    kill $PIDS 2>/dev/null
    sleep 3
    
    # Forçar se necessário
    PIDS=$(ps aux | grep "python.*main.py" | grep -v grep | awk '{print $2}')
    if [ -n "$PIDS" ]; then
        echo "⚠️  Forçando kill -9..."
        kill -9 $PIDS 2>/dev/null
        sleep 2
    fi
else
    echo "✅ Nenhum processo encontrado"
fi

# Limpar logs antigos
echo "🧹 Limpando logs antigos..."
rm -f /tmp/fastapi*.log

# Iniciar novo servidor
echo "🚀 Iniciando novo servidor..."
cd /home/ubuntu/api_project
nohup python3.11 main.py > /tmp/fastapi.log 2>&1 &
NEW_PID=$!
echo $NEW_PID > /tmp/fastapi.pid

echo "⏳ Aguardando servidor iniciar..."
sleep 5

# Verificar se está rodando
if ps -p $NEW_PID > /dev/null; then
    echo "✅ Servidor iniciado com sucesso!"
    echo "📍 PID: $NEW_PID"
    echo "📍 URL: http://localhost:8000"
    echo "📚 Docs: http://localhost:8000/docs"
    echo ""
    echo "📋 Últimas linhas do log:"
    tail -10 /tmp/fastapi.log
else
    echo "❌ Erro ao iniciar servidor!"
    echo "📋 Log de erro:"
    cat /tmp/fastapi.log
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ Servidor reiniciado com sucesso!"
echo "=========================================="
