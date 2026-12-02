#!/usr/bin/env python3
"""
Verifica o histórico do recurso compartilhado e prova (ou não) a exclusão mútua.

Checa duas coisas:
  1. Sobreposição: nunca pode haver duas ENTRADAs sem uma SAIDA entre elas,
     ou seja, nunca há dois processos dentro da seção crítica ao mesmo tempo.
  2. Integridade: o contador final deve ser igual ao número de acessos
     (nenhum incremento perdido por condição de corrida).

Uso:
  python3 verificar.py            # analisa ./recurso/historico.log
  python3 verificar.py --zerar    # apaga o histórico e zera o contador
"""

import argparse
import os
import sys


def zerar(pasta: str):
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, "contador.txt"), "w") as f:
        f.write("0\n")
    open(os.path.join(pasta, "historico.log"), "w").close()
    print(f"Recurso zerado: {pasta}/contador.txt = 0 e {pasta}/historico.log vazio.")


def analisar(pasta: str) -> int:
    arq = os.path.join(pasta, "historico.log")
    if not os.path.exists(arq):
        print(f"Arquivo {arq} não existe. Rode algum cliente primeiro.")
        return 1

    eventos = []
    with open(arq) as f:
        for linha in f:
            if not linha.strip():
                continue
            ts, hora, cliente, evento, contador = [c.strip() for c in linha.split("|")]
            eventos.append((float(ts), hora, cliente, evento, int(contador)))
    eventos.sort(key=lambda e: e[0])

    print("\nLinha do tempo da seção crítica:")
    print("-" * 62)
    dentro = []        # quem está dentro da seção crítica agora
    max_simultaneos = 0
    violacoes = []
    for ts, hora, cliente, evento, contador in eventos:
        if evento == "ENTRADA":
            dentro.append(cliente)
            if len(dentro) > 1:
                violacoes.append(f"{hora}: {cliente} entrou enquanto {dentro[:-1]} ainda estava(m) dentro")
            print(f"  {hora}  {cliente:<12} ENTROU  (leu {contador})   dentro agora: {dentro}")
        else:
            if cliente in dentro:
                dentro.remove(cliente)
            print(f"  {hora}  {cliente:<12} SAIU    (gravou {contador}) dentro agora: {dentro}")
        max_simultaneos = max(max_simultaneos, len(dentro))
    print("-" * 62)

    acessos = sum(1 for e in eventos if e[3] == "ENTRADA")
    with open(os.path.join(pasta, "contador.txt")) as f:
        contador_final = int(f.read().strip() or 0)

    print(f"Acessos à seção crítica ......: {acessos}")
    print(f"Contador final ...............: {contador_final}")
    print(f"Máx. processos simultâneos ...: {max_simultaneos}")

    ok = not violacoes and contador_final == acessos
    if violacoes:
        print("\nVIOLAÇÕES DE EXCLUSÃO MÚTUA:")
        for v in violacoes:
            print("  - " + v)
    if contador_final != acessos:
        print(f"\nCONDIÇÃO DE CORRIDA: {acessos - contador_final} incremento(s) perdido(s)!")

    print("\nRESULTADO: " + ("OK - exclusão mútua respeitada, nenhum incremento perdido."
                             if ok else "FALHOU - houve acesso simultâneo ao recurso."))
    return 0 if ok else 2


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--recurso", default="recurso", help="pasta do recurso compartilhado")
    p.add_argument("--zerar", action="store_true", help="zera contador e histórico")
    args = p.parse_args()
    if args.zerar:
        zerar(args.recurso)
        return 0
    return analisar(args.recurso)


if __name__ == "__main__":
    sys.exit(main())
