#!/usr/bin/env python3
"""
Monitor da fila do lock: mostra em tempo real os znodes efêmeros+sequenciais
em /locks/recurso, quem é o dono do lock e quem está esperando.
Útil para deixar aberto em um terminal durante o vídeo.

Uso:  python3 monitor.py  [--zk 127.0.0.1:2181] [--lock /locks/recurso]
"""

import argparse
import time
from datetime import datetime

from kazoo.client import KazooClient
from kazoo.exceptions import NoNodeError

from lock_zk import numero_sequencia


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--zk", default="127.0.0.1:2181")
    p.add_argument("--lock", default="/locks/recurso")
    args = p.parse_args()

    zk = KazooClient(hosts=args.zk)
    zk.start(timeout=10)
    zk.ensure_path(args.lock)
    print(f"Monitorando {args.lock} em {args.zk} (Ctrl+C para sair)\n", flush=True)

    @zk.ChildrenWatch(args.lock)
    def mostrar(filhos):
        hora = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        filhos = sorted(filhos, key=numero_sequencia)
        if not filhos:
            print(f"[{hora}] fila vazia -> recurso LIVRE", flush=True)
            return
        partes = []
        for i, nome in enumerate(filhos):
            try:
                dono = zk.get(f"{args.lock}/{nome}")[0].decode()
            except NoNodeError:
                dono = "?"
            papel = "DONO DO LOCK" if i == 0 else f"esperando #{i}"
            partes.append(f"{nome} [{dono}: {papel}]")
        print(f"[{hora}] " + "  |  ".join(partes), flush=True)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        zk.stop()
        zk.close()


if __name__ == "__main__":
    main()
