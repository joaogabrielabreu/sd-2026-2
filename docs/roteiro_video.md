# Roteiro do vídeo (meta: ~12 min)

Dica: grave com o **Windows Terminal** dividido em painéis (Alt+Shift+= / Alt+Shift+-)
ou com 3 a 4 abas do Ubuntu lado a lado. Aumente a fonte (Ctrl + roda do mouse).

---

## Parte 1: Apresentação do ambiente (≈ 3 min)

1. **Contexto (20 s):** "Vou mostrar a exclusão mútua distribuída com o Apache ZooKeeper,
   usando znodes efêmeros e sequenciais e três processos clientes."
2. **Ambiente Linux:** abra o Ubuntu e mostre:
   ```bash
   cat /etc/os-release | head -2      # Ubuntu (WSL2)
   java -version
   python3 --version
   ```
3. **Instalação** (mostre o script e explique cada passo, sem precisar rodar de novo):
   `cat scripts/instalar_zookeeper.sh`, que instala o Java, extrai o tar.gz, cria o `zoo.cfg` e o venv.
4. **Etapa 1, itens 1 a 5** (siga o arquivo `docs/comandos_zkcli.md`):
   - `zkServer.sh version` → **versão 3.10.0**
   - `cat ~/zookeeper/conf/zoo.cfg` → explique `tickTime`, `dataDir`, `clientPort`
   - `zkServer.sh start` e `zkServer.sh status` → **servidor iniciado (standalone)**
   - `zkCli.sh -server 127.0.0.1:2181` → **conexão**
   - `create /trabalho "ola zookeeper"` → **criação**
   - `get /trabalho`, `stat /trabalho` → **consulta**
   - `delete /trabalho`, `ls /` → **remoção**
   - (Bônus, 30 s) `create -e -s /demo/pedido- x` duas vezes: mostre o número sequencial
     crescente e que o efêmero some ao sair do zkCli. Isso prepara a Parte 2.

## Parte 2: Explicação da implementação (≈ 3-4 min)

Abra o `lock_zk.py` no editor e explique o fluxo (o docstring do topo é a "cola"):

1. `create(..., ephemeral=True, sequence=True)`: **pedido de acesso**. O número sequencial
   gerado pelo ZooKeeper define a **ordem** dos pedidos.
2. `get_children` + `sorted`: quem tem o **menor número** é o dono do lock.
3. Se não for o menor: `exists(antecessor, watch=...)` vigia **só o anterior**
   (evita efeito manada) e espera a notificação.
4. `delete(meu_znode)`: **libera**, e isso acorda o próximo da fila.
5. **Efêmero = tolerância a falhas:** se o processo morre, o znode some com a sessão.
6. Destaque: o `threading.Event` só bloqueia a thread até o watch chegar. **Quem decide a
   posse do lock é o ZooKeeper**, então não é um mutex local (atende à regra do enunciado).

Depois mostre rapidamente o `cliente.py`: os 5 passos do enunciado estão comentados
(conectar, solicitar, aguardar, seção crítica, liberar) e o recurso compartilhado
(`contador.txt` com ler → esperar → gravar+1).

## Parte 3: Demonstração dos testes (≈ 4 min)

Deixe um terminal com o **monitor** aberto o tempo todo:
```bash
~/venv-zk/bin/python monitor.py
```

**Teste 1: acesso individual**
```bash
./scripts/teste1_individual.sh
```
Aponte: criou `pedido-000000000X` → "é o MENOR → LOCK ADQUIRIDO" → ENTROU → SAIU → "LOCK LIBERADO".
No monitor: aparece o znode como DONO DO LOCK e depois "fila vazia → recurso LIVRE".

**Teste 2: acesso concorrente (3 processos)**

Opção visual: 3 terminais, dê Enter nos três em sequência rápida:
```bash
source ~/venv-zk/bin/activate
python cliente.py --id Cliente-A --duracao 5 --operacoes 2
python cliente.py --id Cliente-B --duracao 5 --operacoes 2
python cliente.py --id Cliente-C --duracao 5 --operacoes 2
```
ou tudo em um terminal: `./scripts/teste2_concorrente.sh`

Aponte os 4 itens do enunciado:
- **Só um por vez:** só um cliente imprime ">>> ENTROU" de cada vez.
- **Os demais aguardam:** "Recurso OCUPADO... Aguardando o znode anterior ...".
- **Após a liberação, outro obtém:** "Watch disparou ... foi removido" → "LOCK ADQUIRIDO".
- **Todos executam:** `python verificar.py` mostra a linha do tempo, "Máx. processos
  simultâneos: 1" e o contador final igual ao número de acessos (ex.: 6) → **OK**.

**Contraprova (opcional, mas impressiona):**
```bash
./scripts/extra_sem_lock.sh
```
Sem o lock, os 3 entram juntos, o verificar acusa "Máx. simultâneos: 3" e incrementos
perdidos (contador final 1 em vez de 3). Isso prova que é o ZooKeeper que garante a exclusão.

**Falha de um cliente (opcional):** rode 3 clientes com `--duracao 15` e, enquanto o
primeiro está na seção crítica, dê `Ctrl+C` nele (ou feche o terminal). O znode efêmero
some e o próximo assume o lock.

## Parte 4: Considerações finais (≈ 1 min)

- O ZooKeeper resolveu a coordenação: ordem global (sequencial), detecção de falha
  (efêmero) e notificação sem polling (watch).
- Vigiar só o antecessor deixa o algoritmo justo (FIFO) e escalável (sem efeito manada).
- Limitações: o ZooKeeper standalone é ponto único de falha. Em produção se usa um
  *ensemble* (3 ou 5 servidores com quórum). Há também a latência de ida e volta a cada pedido.
- O que aprendi / dificuldades (instalação no WSL, entender watches de disparo único etc.).
