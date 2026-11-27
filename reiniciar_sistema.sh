#!/bin/bash

set -u

echo "=========================================="
echo " REINICIANDO INVENTARIO WITMARSUM"
echo "=========================================="

echo ""
echo "[1/3] Reiniciando servicos..."

if ! sudo systemctl restart inventario-backend.service inventario-frontend.service; then
    echo "[ERRO] Falha ao reiniciar os servicos."
    exit 1
fi

sleep 3

echo ""
echo "[2/3] Verificando servicos..."

FALHA=0

for SERVICO in inventario-backend inventario-frontend; do
    if systemctl is-active --quiet "$SERVICO.service"; then
        echo "[OK] $SERVICO ativo"
    else
        echo "[ERRO] $SERVICO inativo"
        sudo systemctl status "$SERVICO.service" --no-pager
        FALHA=1
    fi
done

echo ""
echo "[3/3] Testando conexoes..."

if curl -fsS http://127.0.0.1:8001/api/v1/health; then
    echo ""
    echo "[OK] API Backend respondendo"
else
    echo "[ERRO] API Backend sem resposta"
    FALHA=1
fi

HTTP_FRONTEND=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:5173/)

if [ "$HTTP_FRONTEND" = "200" ]; then
    echo "[OK] Frontend respondendo (HTTP $HTTP_FRONTEND)"
else
    echo "[ERRO] Frontend retornou HTTP $HTTP_FRONTEND"
    FALHA=1
fi

echo ""
echo "=========================================="

if [ "$FALHA" -eq 0 ]; then
    echo " REINICIALIZACAO CONCLUIDA COM SUCESSO"
else
    echo " ATENCAO: EXISTEM FALHAS NOS SERVICOS"
    echo ""
    echo "Consulte os logs com:"
    echo "sudo journalctl -u inventario-backend -n 50 --no-pager"
    echo "sudo journalctl -u inventario-frontend -n 50 --no-pager"
fi

echo "=========================================="

exit "$FALHA"
