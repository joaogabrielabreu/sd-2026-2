#!/usr/bin/env bash
# TESTE 1 - Acesso individual: um único cliente adquire o lock,
# executa a seção crítica e libera o recurso.
set -euo pipefail
source "$(dirname "$0")/comum.sh"
checar_servidor

titulo "TESTE 1 - ACESSO INDIVIDUAL (1 cliente)"
"$PY" verificar.py --zerar

"$PY" cliente.py --id Cliente-A --zk "$ZK" --duracao 3

titulo "VERIFICAÇÃO"
"$PY" verificar.py
