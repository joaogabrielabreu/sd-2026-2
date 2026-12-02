# Exclusão Mútua Distribuída com Apache ZooKeeper

Trabalho final de Sistemas Distribuídos I: implementação e testes de um **lock distribuído**
usando **znodes efêmeros e sequenciais** do Apache ZooKeeper, com **3 processos clientes
independentes** disputando um recurso compartilhado.

## Ambiente

| Item | Versão |
|---|---|
| Sistema | Ubuntu 26.04 LTS rodando no WSL2 (Windows 11) |
| Apache ZooKeeper | 3.10.0 (modo standalone) |
| Java | OpenJDK (`default-jre-headless`) |
| Python | 3.x + [kazoo](https://kazoo.readthedocs.io/) (cliente ZooKeeper) |

## Estrutura

```
lock_zk.py                    # o algoritmo do lock distribuído (create efêmero+sequencial, watch no antecessor)
cliente.py                    # processo cliente: conecta, pede o lock, executa a seção crítica, libera
verificar.py                  # analisa o histórico e prova que não houve acesso simultâneo
monitor.py                    # mostra a fila de znodes do lock em tempo real
scripts/instalar_zookeeper.sh # Etapa 1: instala Java, extrai e configura o ZooKeeper
scripts/teste1_individual.sh  # Teste 1: 1 cliente
scripts/teste2_concorrente.sh # Teste 2: 3 clientes concorrentes
scripts/extra_sem_lock.sh     # Contraprova: 3 clientes SEM lock (mostra a condição de corrida)
ROTEIRO_APRESENTACAO.md       # passo a passo do vídeo, com todos os comandos e a aba de cada um
```

## Etapa 1: instalação e configuração

```bash
# dentro do Ubuntu (WSL), na pasta do projeto
chmod +x scripts/*.sh
./scripts/instalar_zookeeper.sh /mnt/c/Users/<usuario>/Downloads/apache-zookeeper-3.10.0-bin.tar.gz
source ~/.bashrc

zkServer.sh version      # 1. versão
zkServer.sh start        # 2. inicializa o servidor
zkServer.sh status
zkCli.sh -server 127.0.0.1:2181   # 3. conecta com o cliente de linha de comando
```

Dentro do `zkCli.sh` (itens 4 e 5). O passo a passo completo está em [ROTEIRO_APRESENTACAO.md](ROTEIRO_APRESENTACAO.md):

```
create /trabalho "ola zookeeper"   # 4. cria um znode
get /trabalho                      # 5. consulta
stat /trabalho
delete /trabalho                   # 5. remove
```

## Etapa 2: como o lock funciona

Implementado em [lock_zk.py](lock_zk.py) só com as primitivas do ZooKeeper (sem a receita pronta da kazoo):

1. **Pedir o lock:** o cliente cria `/locks/recurso/pedido-` com as flags **EPHEMERAL + SEQUENTIAL**.
   O ZooKeeper devolve, por exemplo, `pedido-0000000004`. O número define a **ordem global** dos pedidos.
2. **Ver a fila:** `get_children(/locks/recurso)` e ordena pelos números.
3. **É o menor?** Então é o **dono do lock** e entra na seção crítica.
4. **Não é?** Coloca um **watch** (`exists`) **só no znode imediatamente anterior** e espera.
   Quando o anterior é apagado, o ZooKeeper notifica e o cliente volta ao passo 2.
   Vigiar só o antecessor evita o *efeito manada*: cada liberação acorda **um** cliente, não todos.
5. **Liberar:** apaga o próprio znode, e isso dispara o watch do próximo da fila.

**Por que efêmero?** Se um cliente travar ou cair segurando o lock, sua sessão expira e o
ZooKeeper apaga o znode automaticamente, então o lock nunca fica preso para sempre.

**Recurso compartilhado:** a pasta `recurso/`, com `contador.txt` e `historico.log`.
A seção crítica faz *ler contador → esperar N s → gravar contador+1*. Sem exclusão mútua, dois
processos leriam o mesmo valor e um incremento seria perdido. O `verificar.py` checa as duas coisas:
nenhuma sobreposição de ENTRADA/SAIDA e contador final igual ao número de acessos.

## Etapa 3: testes

Com o servidor rodando (`zkServer.sh start`) e, de preferência, o monitor aberto em outro terminal:

```bash
~/venv-zk/bin/python monitor.py          # terminal 1 (opcional, ótimo para o vídeo)

./scripts/teste1_individual.sh           # Teste 1: acesso individual
./scripts/teste2_concorrente.sh          # Teste 2: 3 clientes concorrentes (2 operações cada)
./scripts/extra_sem_lock.sh              # Extra: mesma coisa SEM lock, e o verificar acusa a falha
```

Também dá para rodar o Teste 2 com **3 terminais separados** (fica mais visual no vídeo):

```bash
source ~/venv-zk/bin/activate
python cliente.py --id Cliente-A --duracao 5    # terminal A
python cliente.py --id Cliente-B --duracao 5    # terminal B
python cliente.py --id Cliente-C --duracao 5    # terminal C
python verificar.py                             # depois que todos terminarem
```

Opções do cliente: `--operacoes N`, `--duracao S`, `--atraso S`, `--zk host:porta`, `--lock /caminho`, `--sem-lock`.
