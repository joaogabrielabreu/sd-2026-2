# Funções e variáveis comuns aos scripts de teste (carregado com "source").
PASTA_PROJETO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PASTA_PROJETO"

# Usa o Python do ambiente ~/venv-zk (criado pelo instalar_zookeeper.sh), se existir.
if [ -x "$HOME/venv-zk/bin/python" ]; then
  PY="$HOME/venv-zk/bin/python"
else
  PY="python3"
fi

ZK="${ZK:-127.0.0.1:2181}"

checar_servidor() {
  if ! echo ruok | nc -w 2 127.0.0.1 2181 2>/dev/null | grep -q imok; then
    echo "ERRO: o ZooKeeper não respondeu em $ZK. Rode antes: zkServer.sh start"
    exit 1
  fi
}

titulo() {
  echo
  echo "=================================================================="
  echo "  $1"
  echo "=================================================================="
}
