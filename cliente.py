#!/usr/bin/env python3
"""
Processo cliente que disputa um recurso compartilhado usando o lock
distribuído do ZooKeeper (lock_zk.py).

Recurso compartilhado: a pasta ./recurso/ com
  - contador.txt  -> um contador inteiro (ler, "processar", gravar +1)
  - historico.log -> registro de ENTRADA/SAIDA na seção crítica

A seção crítica faz um "ler -> esperar -> gravar" no contador de propósito:
se dois processos entrassem ao mesmo tempo, os dois leriam o mesmo valor e
um incremento seria perdido (condição de corrida). Com o lock isso não
acontece, e o verificar.py comprova.

Exemplos:
  python3 cliente.py --id Cliente-A
  python3 cliente.py --id Cliente-B --operacoes 2 --duracao 4
  python3 cliente.py --id Cliente-C --sem-lock      # para mostrar o problema
"""

import argparse
import os
import socket
import sys
import time
from datetime import datetime

from kazoo.client import KazooClient, KazooState

from lock_zk import LockDistribuido

CORES = ["\033[96m", "\033[93m", "\033[95m", "\033[92m", "\033[94m", "\033[91m"]
RESET = "\033[0m"


def agora() -> str:
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


def criar_logger(identificador: str):
    cor = CORES[sum(map(ord, identificador)) % len(CORES)] if sys.stdout.isatty() else ""
    fim = RESET if cor else ""

    def log(msg: str):
        print(f"{cor}[{agora()}] [{identificador}] {msg}{fim}", flush=True)

    return log


# ------------------------------------------------------------ recurso
def caminhos_recurso(pasta: str):
    os.makedirs(pasta, exist_ok=True)
    return os.path.join(pasta, "contador.txt"), os.path.join(pasta, "historico.log")


def ler_contador(arq: str) -> int:
    try:
        with open(arq) as f:
            return int(f.read().strip() or 0)
    except FileNotFoundError:
        return 0


def registrar(historico: str, identificador: str, evento: str, contador: int):
    # Formato: timestamp_epoch | hora | cliente | evento | contador
    linha = f"{time.time():.6f} | {agora()} | {identificador} | {evento} | {contador}\n"
    with open(historico, "a") as f:
        f.write(linha)
        f.flush()
        os.fsync(f.fileno())


def secao_critica(pasta: str, identificador: str, duracao: float, log):
    arq_contador, arq_historico = caminhos_recurso(pasta)

    valor = ler_contador(arq_contador)
    registrar(arq_historico, identificador, "ENTRADA", valor)
    log(f">>> ENTROU na seção crítica. Leu contador = {valor}. Trabalhando por {duracao:.1f}s...")

    time.sleep(duracao)  # simula processamento (janela de condição de corrida)

    novo = valor + 1
    with open(arq_contador, "w") as f:
        f.write(f"{novo}\n")
        f.flush()
        os.fsync(f.fileno())
    registrar(arq_historico, identificador, "SAIDA", novo)
    log(f"<<< SAIU da seção crítica. Gravou contador = {novo}.")


# ---------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser(description="Cliente que disputa um recurso via lock no ZooKeeper")
    p.add_argument("--id", default=f"{socket.gethostname()}-{os.getpid()}", help="nome do cliente")
    p.add_argument("--zk", default="127.0.0.1:2181", help="endereço do ZooKeeper (host:porta)")
    p.add_argument("--lock", default="/locks/recurso", help="caminho do znode do lock")
    p.add_argument("--recurso", default="recurso", help="pasta do recurso compartilhado")
    p.add_argument("--operacoes", type=int, default=1, help="quantas vezes entrar na seção crítica")
    p.add_argument("--duracao", type=float, default=3.0, help="segundos dentro da seção crítica")
    p.add_argument("--atraso", type=float, default=0.0, help="segundos antes do primeiro pedido")
    p.add_argument("--sem-lock", action="store_true", help="NÃO usa o lock (demonstra a condição de corrida)")
    args = p.parse_args()

    log = criar_logger(args.id)

    # 1. Conectar-se ao servidor ZooKeeper
    zk = KazooClient(hosts=args.zk, timeout=6.0)
    encerrando = False  # True quando nós mesmos fechamos a sessão

    def ao_mudar_estado(estado):
        if encerrando:
            return
        if estado == KazooState.SUSPENDED:
            log("!! Conexão com o ZooKeeper SUSPENSA")
        elif estado == KazooState.LOST:
            log("!! Sessão com o ZooKeeper PERDIDA (znodes efêmeros apagados)")

    zk.add_listener(ao_mudar_estado)
    log(f"Conectando ao ZooKeeper em {args.zk}...")
    zk.start(timeout=10)
    log(f"Conectado. Id da sessão = 0x{zk.client_id[0]:x}")

    lock = LockDistribuido(zk, args.lock, args.id, log)

    try:
        if args.atraso > 0:
            time.sleep(args.atraso)

        for i in range(1, args.operacoes + 1):
            prefixo = f"[op {i}/{args.operacoes}] " if args.operacoes > 1 else ""
            if args.sem_lock:
                log(f"{prefixo}MODO SEM LOCK: entrando direto na seção crítica!")
                secao_critica(args.recurso, args.id, args.duracao, log)
                continue

            # 2. Solicitar acesso  /  3. Aguardar a vez se estiver ocupado
            log(f"{prefixo}Solicitando acesso ao recurso compartilhado...")
            t0 = time.time()
            lock.adquirir()
            log(f"{prefixo}Esperou {time.time() - t0:.2f}s pelo lock")
            try:
                # 4. Executar a operação na seção crítica
                secao_critica(args.recurso, args.id, args.duracao, log)
            finally:
                # 5. Liberar o recurso
                lock.liberar()

        log("Terminei todas as operações.")
    except KeyboardInterrupt:
        log("Interrompido (Ctrl+C). Liberando o lock, se houver...")
        lock.liberar()
    finally:
        encerrando = True
        zk.stop()
        zk.close()
        log("Desconectado do ZooKeeper.")


if __name__ == "__main__":
    main()
