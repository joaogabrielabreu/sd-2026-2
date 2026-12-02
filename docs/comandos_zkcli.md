# Etapa 1: comandos de demonstração

## No terminal do Ubuntu

```bash
# 1. Versão do ZooKeeper
zkServer.sh version
ls ~/zookeeper -l              # mostra o atalho para apache-zookeeper-3.10.0-bin

# Configuração usada
cat ~/zookeeper/conf/zoo.cfg

# 2. Inicialização do servidor
zkServer.sh start
zkServer.sh status             # "Mode: standalone"
echo srvr | nc localhost 2181  # versão, latência, nº de znodes, modo
jps                            # (se tiver JDK) mostra o processo QuorumPeerMain

# 3. Conexão com o cliente de linha de comando
zkCli.sh -server 127.0.0.1:2181
```

## Dentro do zkCli.sh

```
# 3. Conectado. Mostra a versão do lado do cliente
version
ls /

# 4. Criação de um znode (persistente, com dados)
create /trabalho "ola zookeeper"
ls /

# 5a. Consulta do znode
get /trabalho
stat /trabalho
set /trabalho "dado alterado"
get /trabalho

# (Bônus, ligado à Etapa 2) znodes efêmeros e sequenciais na mão
create /demo
create -s /demo/pedido- "A"        # -> /demo/pedido-0000000000
create -s /demo/pedido- "B"        # -> /demo/pedido-0000000001
create -e -s /demo/pedido- "C"     # efêmero+sequencial: some quando esta sessão fechar
ls /demo

# 5b. Remoção do znode
delete /trabalho
ls /
deleteall /demo

quit
```

## Ver a fila do lock durante os testes

```
zkCli.sh -server 127.0.0.1:2181
ls /locks/recurso
get /locks/recurso/pedido-0000000000
stat /locks/recurso/pedido-0000000000     # ephemeralOwner != 0 indica znode efêmero
```

## Parar o servidor

```bash
zkServer.sh stop
```
