"""
Lock distribuído (exclusão mútua) implementado sobre o Apache ZooKeeper.

Usa SOMENTE as operações básicas do ZooKeeper (create, get_children, exists
com watch, delete). A receita pronta de lock da biblioteca kazoo NÃO é usada:
o algoritmo está todo implementado aqui.

Algoritmo (receita clássica de lock do ZooKeeper):

  1. Cada cliente cria um znode EFÊMERO e SEQUENCIAL dentro do nó do lock,
     ex.: /locks/recurso/pedido-0000000007
     - SEQUENCIAL: o próprio ZooKeeper acrescenta um número crescente ao nome,
       definindo a ORDEM GLOBAL de chegada dos pedidos.
     - EFÊMERO: o znode existe só enquanto a sessão do cliente estiver viva.
       Se o processo cair, o ZooKeeper apaga o znode sozinho e o lock nunca
       fica preso.
  2. O cliente lista os filhos do nó do lock e ordena pelo número de sequência.
  3. Se o seu znode é o MENOR, ele é o dono do lock e pode entrar na seção
     crítica.
  4. Senão, coloca um watch (exists) APENAS no znode imediatamente ANTERIOR ao
     seu e espera esse znode ser apagado. Quando o watch dispara, volta ao
     passo 2. Vigiar só o antecessor evita o "efeito manada" (herd effect):
     cada liberação acorda um único cliente, e não todos.
  5. Para liberar o lock, o cliente apaga o próprio znode.
"""

import threading

from kazoo.client import KazooClient
from kazoo.exceptions import NoNodeError

PREFIXO = "pedido-"


def numero_sequencia(nome_znode: str) -> int:
    """'pedido-0000000007' -> 7"""
    return int(nome_znode.rsplit("-", 1)[1])


class LockDistribuido:
    def __init__(self, zk: KazooClient, caminho_lock: str, identificador: str, log=print):
        self.zk = zk
        self.caminho_lock = caminho_lock.rstrip("/")
        self.identificador = identificador
        self.log = log
        self.meu_znode = None  # caminho completo do znode criado por este cliente

    # ------------------------------------------------------------------ util
    def _dono(self, nome_znode: str) -> str:
        """Lê o conteúdo do znode (o id do cliente que o criou)."""
        try:
            dados, _ = self.zk.get(f"{self.caminho_lock}/{nome_znode}")
            return dados.decode()
        except NoNodeError:
            return "?"

    def _fila_formatada(self, filhos):
        return " -> ".join(f"{n}({self._dono(n)})" for n in filhos)

    # ------------------------------------------------------------- adquirir
    def adquirir(self):
        # Garante que o nó pai do lock exista (nó persistente comum).
        self.zk.ensure_path(self.caminho_lock)

        # Passo 1: registra o pedido com um znode EFÊMERO + SEQUENCIAL.
        self.meu_znode = self.zk.create(
            f"{self.caminho_lock}/{PREFIXO}",
            value=self.identificador.encode(),
            ephemeral=True,
            sequence=True,
        )
        meu_nome = self.meu_znode.rsplit("/", 1)[1]
        self.log(f"Pedido registrado -> criei o znode efêmero+sequencial {self.meu_znode}")

        while True:
            # Passo 2: lista e ordena a fila de pedidos.
            filhos = sorted(self.zk.get_children(self.caminho_lock), key=numero_sequencia)
            if meu_nome not in filhos:
                # Só acontece se a sessão expirou e o ZooKeeper apagou o znode.
                raise RuntimeError("Meu znode sumiu (sessão expirada?). Pedido perdido.")

            posicao = filhos.index(meu_nome)

            # Passo 3: sou o menor? Então tenho o lock.
            if posicao == 0:
                self.log(f"Fila: {self._fila_formatada(filhos)}")
                self.log(f"Meu znode ({meu_nome}) é o MENOR da fila -> LOCK ADQUIRIDO")
                return

            # Passo 4: vigia apenas o antecessor imediato.
            anterior = filhos[posicao - 1]
            caminho_anterior = f"{self.caminho_lock}/{anterior}"
            dono_anterior = self._dono(anterior)

            # O Event só serve para bloquear esta thread até a NOTIFICAÇÃO do
            # ZooKeeper chegar. Quem decide a ordem e a posse do lock é o
            # ZooKeeper (znodes sequenciais), não um mutex local.
            notificado = threading.Event()

            def watcher(_evento):
                notificado.set()

            if self.zk.exists(caminho_anterior, watch=watcher) is None:
                # O antecessor sumiu entre o get_children e o exists: reavalia.
                continue

            self.log(f"Fila: {self._fila_formatada(filhos)}")
            self.log(
                f"Recurso OCUPADO. Estou na posição {posicao + 1} da fila. "
                f"Aguardando o znode anterior {anterior} ({dono_anterior}) ser removido..."
            )
            notificado.wait()
            self.log(f"Watch disparou: {anterior} ({dono_anterior}) foi removido. Reavaliando a fila...")

    # -------------------------------------------------------------- liberar
    def liberar(self):
        if self.meu_znode is None:
            return
        try:
            self.zk.delete(self.meu_znode)
            self.log(f"Lock LIBERADO -> apaguei o znode {self.meu_znode}")
        except NoNodeError:
            self.log(f"Znode {self.meu_znode} já não existia (sessão expirada?)")
        finally:
            self.meu_znode = None

    # Permite usar:  with LockDistribuido(...):  seção crítica
    def __enter__(self):
        self.adquirir()
        return self

    def __exit__(self, *exc):
        self.liberar()
        return False
