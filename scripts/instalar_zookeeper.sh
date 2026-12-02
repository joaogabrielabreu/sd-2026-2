#!/usr/bin/env bash
# Instala e configura o Apache ZooKeeper (modo standalone) no Ubuntu/WSL.
#
# Uso:
#   ./scripts/instalar_zookeeper.sh /mnt/c/Users/<voce>/Downloads/apache-zookeeper-3.10.0-bin.tar.gz
#
# O que faz:
#   1. Instala Java (requisito do ZooKeeper), python3-venv e netcat
#   2. Extrai o ZooKeeper em ~/ e cria o atalho ~/zookeeper
#   3. Cria o conf/zoo.cfg
#   4. Cria o ambiente Python ~/venv-zk com a biblioteca kazoo
#   5. Coloca ~/zookeeper/bin no PATH
set -euo pipefail

TARBALL="${1:?Informe o caminho do apache-zookeeper-X.Y.Z-bin.tar.gz}"
PASTA_PROJETO="$(cd "$(dirname "$0")/.." && pwd)"
NOME="$(basename "$TARBALL" .tar.gz)"          # ex.: apache-zookeeper-3.10.0-bin
ZK_HOME="$HOME/zookeeper"
ZK_DADOS="$HOME/zookeeper-dados"

echo "==> 1. Instalando Java, python3-venv e netcat"
if command -v java >/dev/null && command -v nc >/dev/null && python3 -c "import ensurepip" 2>/dev/null; then
  echo "(já instalados)"
else
  sudo apt-get update -qq
  sudo apt-get install -y -qq default-jre-headless python3-venv netcat-openbsd
fi
java -version

echo "==> 2. Extraindo $NOME em $HOME"
tar -xzf "$TARBALL" -C "$HOME"
ln -sfn "$HOME/$NOME" "$ZK_HOME"
mkdir -p "$ZK_DADOS"

echo "==> 3. Criando $ZK_HOME/conf/zoo.cfg"
cat > "$ZK_HOME/conf/zoo.cfg" <<EOF
# Unidade básica de tempo do ZooKeeper (ms). Heartbeats e timeouts são múltiplos dela.
tickTime=2000
# Onde o ZooKeeper guarda snapshots e logs de transação.
dataDir=$ZK_DADOS
# Porta em que os clientes se conectam.
clientPort=2181
# Limites usados apenas em cluster (mantidos com o padrão).
initLimit=10
syncLimit=5
# Libera os comandos de 4 letras usados na demonstração (echo srvr | nc localhost 2181).
4lw.commands.whitelist=srvr,stat,ruok,mntr,cons
EOF
cat "$ZK_HOME/conf/zoo.cfg"

echo "==> 4. Criando ambiente Python ~/venv-zk com kazoo"
python3 -m venv "$HOME/venv-zk"
"$HOME/venv-zk/bin/pip" install -q --upgrade pip
"$HOME/venv-zk/bin/pip" install -q -r "$PASTA_PROJETO/requirements.txt"

echo "==> 5. Configurando PATH no ~/.bashrc"
if ! grep -q 'ZOOKEEPER_HOME' "$HOME/.bashrc"; then
  {
    echo ''
    echo '# Apache ZooKeeper'
    echo 'export ZOOKEEPER_HOME="$HOME/zookeeper"'
    echo 'export PATH="$ZOOKEEPER_HOME/bin:$PATH"'
  } >> "$HOME/.bashrc"
fi

echo
echo "Instalação concluída. Abra um novo terminal (ou rode: source ~/.bashrc) e use:"
echo "  zkServer.sh start     # inicia o servidor"
echo "  zkServer.sh status    # verifica"
echo "  zkCli.sh -server 127.0.0.1:2181"
