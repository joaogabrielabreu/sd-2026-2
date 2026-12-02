# Roteiro da apresentação: passo a passo com todos os comandos

Vídeo de **10 a 15 minutos** (meta: ~12 min), dividido nas 4 partes pedidas no enunciado.
Todos os comandos rodam no **Ubuntu (WSL)**, em **4 abas** do Windows Terminal.

## As 4 abas

| Aba | Nome sugerido | Para que serve |
|---|---|---|
| **ABA 1** | `Servidor` | Ambiente, servidor ZooKeeper (`zkServer.sh`) e, nos testes, o **monitor da fila** |
| **ABA 2** | `zkCli / Cliente-A` | `zkCli.sh` na Etapa 1. Nos testes, roda o **Cliente-A**, o verificador e os scripts |
| **ABA 3** | `Cliente-B` | Processo **Cliente-B** |
| **ABA 4** | `Cliente-C` | Processo **Cliente-C** |

> Dica: no Windows Terminal, renomeie a aba com clique direito → *Renomear guia*. Se preferir
> painéis lado a lado na mesma janela, use **Alt+Shift+=** (divide na vertical) e
> **Alt+Shift+-** (divide na horizontal). Aumente a fonte com **Ctrl + roda do mouse**.

---

## 0. Preparação (antes de começar a gravar, NÃO entra no vídeo)

**Em CADA uma das 4 abas** (abra o Ubuntu 4 vezes):

```bash
cd "/mnt/c/Users/jgabr/Área de Trabalho/trabalho-zookeeper"
source ~/venv-zk/bin/activate
clear
```

**Só na ABA 1**, deixe o servidor parado para mostrar ele subindo no vídeo:

```bash
zkServer.sh stop
clear
```

**Só na ABA 2**, zere o recurso compartilhado:

```bash
python verificar.py --zerar
clear
```

Deixe também o **VS Code** aberto na pasta `trabalho-zookeeper` (para a Parte 2), com
`lock_zk.py` e `cliente.py` abertos.

Volte para a **ABA 1** e comece a gravar.

---

## PARTE 1: Apresentação do ambiente (≈ 3 min)

### 1.1 Introdução (fale, sem comando)

> "Neste trabalho vou mostrar a exclusão mútua distribuída com o Apache ZooKeeper.
> Vou instalar e configurar o ZooKeeper num ambiente Linux, depois mostrar um lock
> distribuído implementado com znodes efêmeros e sequenciais, e testar com três
> processos clientes independentes disputando o mesmo recurso."

### 1.2 Ambiente Linux: **ABA 1**

```bash
cat /etc/os-release | head -2
java -version
python3 --version
```

> Fale: "Estou num Ubuntu rodando no WSL2 do Windows. O ZooKeeper é escrito em Java,
> por isso o Java é pré-requisito. Os clientes eu fiz em Python."

### 1.3 Como foi feita a instalação: **ABA 1**

```bash
cat scripts/instalar_zookeeper.sh
```

> Fale: "Esse script automatiza a instalação: instala o Java, extrai o
> `apache-zookeeper-3.10.0-bin.tar.gz` na minha home, cria o arquivo de configuração
> `zoo.cfg`, cria um ambiente Python com a biblioteca kazoo e coloca os scripts do
> ZooKeeper no PATH."
>
> (Ele já foi executado, não precisa rodar de novo. Se quiser mostrar, o comando foi:
> `bash scripts/instalar_zookeeper.sh /mnt/c/Users/jgabr/Downloads/apache-zookeeper-3.10.0-bin.tar.gz`)

```bash
ls -l ~ | grep zookeeper
ls ~/zookeeper
```

### 1.4 Etapa 1, item 1: versão do ZooKeeper: **ABA 1**

```bash
zkServer.sh version
```

> Aponte: **Apache ZooKeeper, version 3.10.0**.

### 1.5 Configuração: **ABA 1**

```bash
cat ~/zookeeper/conf/zoo.cfg
```

> Explique: `tickTime=2000` é a unidade de tempo base (heartbeats e timeouts de sessão são
> múltiplos dela). `dataDir` é onde ficam os snapshots e logs de transação. `clientPort=2181`
> é a porta dos clientes. `4lw.commands.whitelist` libera os comandos de diagnóstico.

### 1.6 Etapa 1, item 2: inicialização do servidor: **ABA 1**

```bash
zkServer.sh start
zkServer.sh status
echo srvr | nc localhost 2181
```

> Aponte: `STARTED`, `Mode: standalone` e, no `srvr`, a versão e o número de znodes.

### 1.7 Etapa 1, item 3: conexão com o zkCli.sh: **ABA 2**

```bash
zkCli.sh -server 127.0.0.1:2181
```

> Aponte a linha `WATCHER:: WatchedEvent state:SyncConnected` e o prompt `[zk: ... (CONNECTED) 0]`.

Dentro do zkCli (ainda na **ABA 2**):

```
version
ls /
```

### 1.8 Etapa 1, item 4: criação de um znode: **ABA 2** (zkCli)

```
create /trabalho "ola zookeeper"
ls /
```

### 1.9 Etapa 1, item 5: consulta e remoção do znode: **ABA 2** (zkCli)

```
get /trabalho
stat /trabalho
set /trabalho "dado alterado"
get /trabalho
delete /trabalho
ls /
```

> Explique no `stat`: `ephemeralOwner = 0x0` significa que é um znode **persistente**.

### 1.10 Bônus (prepara a Parte 2): efêmero + sequencial na mão: **ABA 2** (zkCli)

```
create /demo
create -e -s /demo/pedido- "A"
create -e -s /demo/pedido- "B"
create -e -s /demo/pedido- "C"
ls /demo
stat /demo/pedido-0000000000
```

> Fale: "Com `-s` o próprio ZooKeeper coloca um número sequencial crescente no nome: é isso que
> define a ordem dos pedidos. Com `-e` o znode é efêmero: o `ephemeralOwner` agora é o id da
> minha sessão, e ele vai sumir quando eu sair."

```
quit
```

Ainda na **ABA 2**, reconecte e mostre que os efêmeros sumiram:

```bash
zkCli.sh -server 127.0.0.1:2181
```
```
ls /demo
deleteall /demo
quit
```

```bash
clear
```

---

## PARTE 2: Explicação da implementação (≈ 3-4 min)

Mude para o **VS Code** (fora das abas).

### 2.1 `lock_zk.py`: o algoritmo do lock

Percorra o arquivo e explique os 5 passos (o comentário no topo do arquivo serve de "cola"):

1. **`adquirir()` → `zk.create(..., ephemeral=True, sequence=True)`**: o cliente registra seu
   pedido criando `/locks/recurso/pedido-XXXXXXXXXX`. O número sequencial dá a **ordem global**.
2. **`get_children` + `sorted(..., key=numero_sequencia)`**: lê a fila de pedidos em ordem.
3. **`if posicao == 0`**: quem tem o **menor número** é o dono do lock.
4. **`zk.exists(caminho_anterior, watch=watcher)`**: se não é o menor, vigia **somente o znode
   imediatamente anterior**. Isso evita o *efeito manada*: cada liberação acorda um único
   cliente, não todos. Quando o watch dispara, volta ao passo 2.
5. **`liberar()` → `zk.delete(meu_znode)`**: apaga o próprio znode, o que dispara o watch do próximo.

Pontos para destacar:
- **Por que efêmero?** Se o processo cair segurando o lock, a sessão expira e o ZooKeeper apaga
  o znode sozinho. O lock nunca fica preso.
- **Não é mutex local:** o `threading.Event` só bloqueia a thread até a notificação do watch
  chegar. **Quem decide a ordem e a posse do lock é o ZooKeeper.** A receita pronta de lock da
  kazoo não foi usada: o algoritmo está todo implementado à mão.

### 2.2 `cliente.py`: o processo cliente

Mostre que os **5 passos do enunciado** estão comentados no `main()`:

1. Conectar-se ao servidor: `KazooClient(...)`, `zk.start()`
2. Solicitar acesso, e 3. aguardar a vez: `lock.adquirir()`
4. Executar a seção crítica: `secao_critica(...)`
5. Liberar o recurso: `lock.liberar()`

E explique o **recurso compartilhado** (`secao_critica`): a pasta `recurso/` com um contador.
A seção crítica faz **ler o contador → esperar alguns segundos → gravar contador + 1**. Se dois
processos entrassem juntos, os dois leriam o mesmo valor e um incremento seria perdido. Cada
entrada e saída fica registrada em `recurso/historico.log`.

### 2.3 `verificar.py` e `monitor.py` (rápido)

- `verificar.py`: lê o histórico e prova que **nunca houve 2 processos dentro ao mesmo tempo** e
  que o **contador final = número de acessos**.
- `monitor.py`: mostra a fila de znodes do lock em tempo real.

Volte para o terminal.

---

## PARTE 3: Demonstração dos testes (≈ 4-5 min)

### 3.1 Ligar o monitor da fila: **ABA 1**

```bash
python monitor.py
```

> Deixe rodando durante todos os testes. Ele imprime uma linha toda vez que a fila muda:
> quem é o **DONO DO LOCK** e quem está **esperando**.

### 3.2 TESTE 1: Acesso individual

**ABA 2**:

```bash
python verificar.py --zerar
python cliente.py --id Cliente-A --duracao 4
```

> Aponte, na ABA 2:
> - `Conectado. Id da sessão = ...` (**conectou**)
> - `criei o znode efêmero+sequencial /locks/recurso/pedido-...` (**solicitou**)
> - `é o MENOR da fila -> LOCK ADQUIRIDO` (**adquiriu**)
> - `>>> ENTROU na seção crítica` ... `<<< SAIU` (**executou**)
> - `Lock LIBERADO -> apaguei o znode` (**liberou**)
>
> Na ABA 1 (monitor): aparece `[Cliente-A: DONO DO LOCK]` e depois `fila vazia -> recurso LIVRE`.

Ainda na **ABA 2**:

```bash
python verificar.py
```

> Aponte: `Acessos: 1`, `Contador final: 1`, `RESULTADO: OK`.

### 3.3 TESTE 2: Acesso concorrente (3 processos)

**ABA 2**, zere o recurso:

```bash
python verificar.py --zerar
```

Agora digite os comandos abaixo **sem apertar Enter**, um em cada aba:

**ABA 2**:
```bash
python cliente.py --id Cliente-A --duracao 5 --operacoes 2
```

**ABA 3**:
```bash
python cliente.py --id Cliente-B --duracao 5 --operacoes 2
```

**ABA 4**:
```bash
python cliente.py --id Cliente-C --duracao 5 --operacoes 2
```

Depois aperte **Enter na ABA 2, na ABA 3 e na ABA 4, o mais rápido possível** (em 1 ou 2
segundos). Assim os três pedem o lock quase ao mesmo tempo.

> Aponte os 4 itens do enunciado enquanto roda (são 6 acessos de 5 s, cerca de 30 s no total):
> - **Apenas um por vez na seção crítica:** só uma aba mostra `>>> ENTROU` de cada vez.
> - **Os demais aguardam:** nas outras abas aparece `Recurso OCUPADO. Estou na posição N da fila.
>   Aguardando o znode anterior pedido-... ser removido...`
> - **Após a liberação, outro obtém o lock:** `Watch disparou: pedido-... foi removido` e logo
>   depois `LOCK ADQUIRIDO`.
> - **Todos executam:** cada aba termina com `Terminei todas as operações.`
>
> Na ABA 1 (monitor), mostre a fila andando: `DONO DO LOCK | esperando #1 | esperando #2`.

Quando as 3 abas terminarem, na **ABA 2**:

```bash
python verificar.py
```

> Aponte: a linha do tempo com ENTROU/SAIU **sempre alternados**, `Máx. processos simultâneos: 1`,
> `Acessos: 6`, `Contador final: 6`, `RESULTADO: OK`.

> **Plano B:** se não der para apertar Enter rápido nas 3 abas, rode tudo de uma vez na **ABA 2**:
> `bash scripts/teste2_concorrente.sh 2 3`. Ele dispara os 3 processos com 0,1 s de diferença
> e já roda o verificador no final.

### 3.4 Contraprova: SEM o lock (opcional, mas mostra por que o ZooKeeper importa)

**ABA 2**:

```bash
bash scripts/extra_sem_lock.sh
```

> Aponte: os três entram juntos (`dentro agora: ['Cliente-A', 'Cliente-B', 'Cliente-C']`),
> `Máx. processos simultâneos: 3`, `Contador final: 1` em vez de 3,
> `CONDIÇÃO DE CORRIDA: 2 incremento(s) perdido(s)!` e `RESULTADO: FALHOU`.
> "Sem a coordenação do ZooKeeper, o recurso é corrompido."

### 3.5 Falha de um cliente (opcional): o znode efêmero em ação

**ABA 2**, zere o recurso:

```bash
python verificar.py --zerar
```

Digite sem apertar Enter e depois aperte Enter na ordem **ABA 2 → ABA 3 → ABA 4**:

**ABA 2**:
```bash
python cliente.py --id Cliente-A --duracao 20
```

**ABA 3**:
```bash
python cliente.py --id Cliente-B --duracao 5
```

**ABA 4**:
```bash
python cliente.py --id Cliente-C --duracao 5
```

Enquanto o Cliente-A está **dentro da seção crítica**, mate o processo na **ABA 2** com
**Ctrl+\\** (Ctrl + barra invertida). Ele morre na hora, sem liberar o lock.

> Fale: "Simulei uma falha. O Cliente-A morreu segurando o lock e não apagou o znode dele."
>
> Mostre na ABA 1 (monitor) que o znode do Cliente-A **continua lá por alguns segundos**. Depois
> que a sessão expira (cerca de 6 s), o ZooKeeper **apaga o znode efêmero sozinho**, o watch do
> Cliente-B dispara (**ABA 3**) e ele assume o lock. Em seguida vem o Cliente-C (**ABA 4**).

### 3.6 Encerrar: **ABA 1**

Pare o monitor com **Ctrl+C**.

```bash
zkServer.sh stop
```

---

## PARTE 4: Considerações finais (≈ 1 min, fale, sem comando)

- O ZooKeeper resolveu os três problemas da coordenação:
  **ordem global** (znodes sequenciais), **detecção de falhas** (znodes efêmeros que somem com a
  sessão) e **notificação sem polling** (watches).
- Vigiar só o antecessor deixa o lock **justo** (atende na ordem de chegada, FIFO) e **escalável**
  (sem efeito manada).
- O verificador provou: com o lock, nenhum acesso simultâneo e nenhum incremento perdido. Sem o
  lock, condição de corrida.
- **Limitações:** aqui o ZooKeeper roda standalone, então é um **ponto único de falha**. Em
  produção se usa um *ensemble* de 3 ou 5 servidores com quórum. Cada pedido de lock também custa
  idas e voltas na rede.
- Dificuldades e aprendizados (personalize): instalação no WSL, entender que o watch dispara uma
  vez só e precisa ser recolocado, por que vigiar só o antecessor etc.

---

## Depois de gravar: liberar a memória do Windows

**ABA 1** (se o servidor ainda estiver ligado):
```bash
zkServer.sh stop
```

**PowerShell do Windows**:
```powershell
wsl --shutdown
```

## Cola rápida (resumo por aba)

| Momento | ABA 1: Servidor | ABA 2: zkCli / Cliente-A | ABA 3: Cliente-B | ABA 4: Cliente-C |
|---|---|---|---|---|
| Parte 1 | `cat /etc/os-release`, `java -version`, `cat scripts/instalar_zookeeper.sh`, `zkServer.sh version`, `cat ~/zookeeper/conf/zoo.cfg`, `zkServer.sh start`, `zkServer.sh status`, `echo srvr \| nc localhost 2181` | `zkCli.sh -server 127.0.0.1:2181` → `create`, `get`, `stat`, `set`, `delete`, `create -e -s` | (não usa) | (não usa) |
| Parte 2 | VS Code | VS Code | VS Code | VS Code |
| Teste 1 | `python monitor.py` | `python verificar.py --zerar` → `python cliente.py --id Cliente-A --duracao 4` → `python verificar.py` | (não usa) | (não usa) |
| Teste 2 | monitor rodando | `python verificar.py --zerar` → `python cliente.py --id Cliente-A --duracao 5 --operacoes 2` → `python verificar.py` | `python cliente.py --id Cliente-B --duracao 5 --operacoes 2` | `python cliente.py --id Cliente-C --duracao 5 --operacoes 2` |
| Sem lock | monitor rodando | `bash scripts/extra_sem_lock.sh` | (não usa) | (não usa) |
| Falha | monitor rodando | `python verificar.py --zerar` → `python cliente.py --id Cliente-A --duracao 20` → **Ctrl+\\** | `python cliente.py --id Cliente-B --duracao 5` | `python cliente.py --id Cliente-C --duracao 5` |
| Fim | Ctrl+C, `zkServer.sh stop` | | | |
