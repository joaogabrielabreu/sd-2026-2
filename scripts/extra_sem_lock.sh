#!/usr/bin/env bash
# EXTRA (contraprova) - os mesmos 3 clientes, mas SEM o lock do ZooKeeper.
# Mostra a condição de corrida: entram juntos na seção crítica e incrementos
# do contador são perdidos. Serve para comparar com o Teste 2.
set -euo pipefail
source "$(dirname "$0")/comum.sh"

titulo "EXTRA - 3 CLIENTES SEM LOCK (o que acontece sem exclusão mútua)"
"$PY" verificar.py --zerar

"$PY" cliente.py --id Cliente-A --zk "$ZK" --duracao 2 --sem-lock --atraso 0.0 &
"$PY" cliente.py --id Cliente-B --zk "$ZK" --duracao 2 --sem-lock --atraso 0.1 &
"$PY" cliente.py --id Cliente-C --zk "$ZK" --duracao 2 --sem-lock --atraso 0.2 &
wait

titulo "VERIFICAÇÃO"
"$PY" verificar.py || true
