#!/usr/bin/env bash
# TESTE 2 - Acesso concorrente: três processos clientes independentes pedem
# o lock com intervalos de poucos milissegundos entre si.
#
# Uso: ./scripts/teste2_concorrente.sh [operacoes_por_cliente] [duracao_secao_critica]
set -euo pipefail
source "$(dirname "$0")/comum.sh"
checar_servidor

OPS="${1:-2}"
DURACAO="${2:-3}"

titulo "TESTE 2 - ACESSO CONCORRENTE (3 clientes, $OPS operação(ões) cada)"
"$PY" verificar.py --zerar

# Três processos SEPARADOS (PIDs diferentes), disparados quase ao mesmo tempo.
"$PY" cliente.py --id Cliente-A --zk "$ZK" --operacoes "$OPS" --duracao "$DURACAO" --atraso 0.0 &
PID_A=$!
"$PY" cliente.py --id Cliente-B --zk "$ZK" --operacoes "$OPS" --duracao "$DURACAO" --atraso 0.1 &
PID_B=$!
"$PY" cliente.py --id Cliente-C --zk "$ZK" --operacoes "$OPS" --duracao "$DURACAO" --atraso 0.2 &
PID_C=$!
echo "Processos iniciados: Cliente-A (PID $PID_A), Cliente-B (PID $PID_B), Cliente-C (PID $PID_C)"

wait "$PID_A" "$PID_B" "$PID_C"

titulo "VERIFICAÇÃO"
"$PY" verificar.py
