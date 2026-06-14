"""
Estado completo do jogo Trilha.

Este módulo substitui ``TrilhaState.java``, eliminando o array ``String[27]``
com índices mágicos por atributos nomeados e tipados. Também corrige o bug
do ``getMoves()`` original, que gerava movimentos a partir de posições não
pertencentes ao jogador atual.

Convenção de utilidade (mantida do original Java):
    utility =  1.0 → PRETO venceu
    utility = -1.0 → BRANCO venceu
    utility =  0.0 → jogo em andamento
"""

from __future__ import annotations

import random
import logging
from typing import Optional

from trilha.constants import (
    BRANCO,
    PRETO,
    VAZIO,
    BOARD_SIZE,
    MAX_PIECES,
    MIN_PIECES_TO_PLAY,
    ADJACENCY,
    MILLS_BY_POSITION,
)
from trilha.models.move import Move

logger = logging.getLogger(__name__)


class TrilhaState:
    """
    Estado completo de uma partida de Trilha.

    Encapsula o tabuleiro (24 posições), jogador atual, contadores de peças
    colocadas, flag de captura pendente, utilidade terminal e último movimento.

    O estado é mutável internamente, mas pode ser copiado via :meth:`copy`
    para uso seguro na busca adversarial.

    Attributes:
        move_count: Contador de movimentos sem captura (usado para detectar empate).
        last_move: Último movimento aplicado (usado pela heurística).
    """

    __slots__ = (
        "_board",
        "_current_player",
        "_pieces_placed",
        "_must_eat",
        "_utility",
        "move_count",
        "last_move",
    )

    def __init__(self) -> None:
        """Inicializa o estado com tabuleiro vazio e BRANCO como primeiro jogador."""
        self._board: list[str] = [VAZIO] * BOARD_SIZE
        self._current_player: str = BRANCO
        self._pieces_placed: dict[str, int] = {BRANCO: 0, PRETO: 0}
        self._must_eat: bool = False
        self._utility: float = 0.0
        self.move_count: int = 0
        self.last_move: Optional[Move] = None

    # ------------------------------------------------------------------
    # Propriedades de leitura
    # ------------------------------------------------------------------

    @property
    def current_player(self) -> str:
        """Jogador que deve mover agora."""
        return self._current_player

    @property
    def utility(self) -> float:
        """Valor de utilidade do estado (0.0 se não terminal)."""
        return self._utility

    @property
    def must_eat(self) -> bool:
        """True se o jogador atual deve capturar uma peça adversária."""
        return self._must_eat

    def get_board(self, pos: int) -> str:
        """
        Retorna o conteúdo da posição ``pos``.

        Args:
            pos: Índice da casa (0–23).

        Returns:
            BRANCO, PRETO ou VAZIO.
        """
        return self._board[pos]

    def is_empty(self, pos: int) -> bool:
        """Retorna True se a posição ``pos`` está vazia."""
        return self._board[pos] == VAZIO

    def pieces_placed(self, player: str) -> int:
        """Número de peças já colocadas em jogo pelo ``player``."""
        return self._pieces_placed[player]

    # ------------------------------------------------------------------
    # Geração de movimentos
    # ------------------------------------------------------------------

    def get_moves(self) -> list[Move]:
        """
        Retorna todos os movimentos válidos para o jogador atual.

        Lógica de fase:

        1. **Captura**: se ``must_eat`` é True, retorna posições com peças
           adversárias (origin=-1).
        2. **Colocação**: se o jogador ainda não colocou todas as 9 peças,
           retorna casas vazias (origin=-1).
        3. **Voo** (endgame): se o jogador tem exatamente 3 peças no tabuleiro,
           pode mover para qualquer casa vazia.
        4. **Movimento normal**: desloca peças para casas adjacentes vazias.

        **Correção em relação ao Java original**: o loop de movimento agora
        filtra apenas as peças do jogador atual, evitando movimentos inválidos.

        Returns:
            Lista embaralhada de :class:`Move` válidos.
        """
        result: list[Move] = []

        if self._must_eat:
            opponent = self._opponent()
            for i in range(BOARD_SIZE):
                if self._board[i] == opponent:
                    result.append(Move(origin=-1, destination=i))

        else:
            placed = self._pieces_placed[self._current_player]

            if placed < MAX_PIECES:
                # Fase de colocação: qualquer casa vazia
                for i in range(BOARD_SIZE):
                    if self._board[i] == VAZIO:
                        result.append(Move(origin=-1, destination=i))

            else:
                piece_count = self._count_pieces(self._current_player)

                if piece_count > MIN_PIECES_TO_PLAY:
                    # Movimento normal: casas adjacentes vazias a partir das
                    # peças do jogador atual (bugfix em relação ao Java original)
                    for i in range(BOARD_SIZE):
                        if self._board[i] == self._current_player:
                            for adj in ADJACENCY[i]:
                                if self._board[adj] == VAZIO:
                                    result.append(Move(origin=i, destination=adj))
                else:
                    # Fase de voo (3 peças): qualquer casa vazia
                    for i in range(BOARD_SIZE):
                        if self._board[i] == self._current_player:
                            for j in range(BOARD_SIZE):
                                if self._board[j] == VAZIO:
                                    result.append(Move(origin=i, destination=j))

        random.shuffle(result)
        return result

    def mark(self, move: Move) -> None:
        """
        Aplica um movimento ao estado, atualizando todas as estruturas internas.

        Verifica a validade do movimento antes de aplicar. Movimentos inválidos
        são silenciosamente ignorados com registro de aviso.

        Ordem de operações:
        1. Valida o movimento.
        2. Aplica captura **ou** coloca/move peça.
        3. Atualiza contador de peças colocadas.
        4. Verifica trinca; se formada, ativa flag ``must_eat``.
        5. Verifica utilidade terminal (apenas após captura).
        6. Alterna jogador.

        Args:
            move: Movimento a aplicar.
        """
        if self._utility != 0.0:
            logger.warning("Jogo já encerrado. Movimento ignorado: %s", move)
            return

        if move not in self.get_moves():
            logger.warning("Movimento inválido ignorado: %s", move)
            return

        self.last_move = move
        origin, destination = move.origin, move.destination

        if self._must_eat:
            # Fase de captura: remove peça adversária
            self._board[destination] = VAZIO
            self._must_eat = False
            self.move_count = 0  # captura reinicia contador de empate
            self._analyze_utility()
            self._switch_player()

        else:
            # Fase de colocação ou movimento
            if origin != -1:
                self._board[origin] = VAZIO
            self._board[destination] = self._current_player

            # Atualiza peças colocadas ou contador de empate
            if self._pieces_placed[self._current_player] < MAX_PIECES:
                self._pieces_placed[self._current_player] += 1
            else:
                self.move_count += 1

            if self._check_mill(destination):
                self._must_eat = True
                logger.debug(
                    "Trinca formada por %s na posição %d",
                    self._current_player,
                    destination,
                )
            else:
                self._switch_player()

    # ------------------------------------------------------------------
    # Verificações de estado
    # ------------------------------------------------------------------

    def _check_mill(self, pos: int) -> bool:
        """
        Verifica se a posição ``pos`` completa uma trinca do jogador atual.

        Usa o índice pré-computado :data:`~trilha.constants.MILLS_BY_POSITION`
        para eficiência O(k) onde k ≤ 3 (máximo de trinças por posição).

        Args:
            pos: Posição recém-ocupada (0–23).

        Returns:
            True se uma trinca foi completada.
        """
        player = self._current_player
        for mill in MILLS_BY_POSITION[pos]:
            if all(self._board[p] == player for p in mill):
                return True
        return False

    def count_pieces_on_board(self) -> dict[str, int]:
        """
        Conta as peças de cada jogador presentes no tabuleiro.

        Returns:
            Dicionário ``{BRANCO: int, PRETO: int}``.
        """
        counts: dict[str, int] = {BRANCO: 0, PRETO: 0}
        for pos in range(BOARD_SIZE):
            piece = self._board[pos]
            if piece in counts:
                counts[piece] += 1
        return counts

    def has_player_below_min_pieces(self) -> bool:
        """
        Verifica se algum jogador atingiu o número mínimo de peças após a
        fase de colocação completa.

        Retorna False durante a fase de colocação (enquanto algum jogador
        ainda não colocou todas as 9 peças).

        Returns:
            True se a condição de derrota por peças foi atingida.
        """
        if (
            self._pieces_placed[BRANCO] < MAX_PIECES
            or self._pieces_placed[PRETO] < MAX_PIECES
        ):
            return False
        counts = self.count_pieces_on_board()
        return counts[BRANCO] < MIN_PIECES_TO_PLAY or counts[PRETO] < MIN_PIECES_TO_PLAY

    def _analyze_utility(self) -> None:
        """
        Calcula e atualiza ``_utility`` após uma captura.

        Convenção (mantida do Java original):
            - utility = -1.0 → BRANCO venceu (jogador atual era BRANCO ao capturar)
            - utility =  1.0 → PRETO venceu  (jogador atual era PRETO  ao capturar)
            - utility =  0.0 → jogo continua
        """
        if self.has_player_below_min_pieces():
            self._utility = -1.0 if self._current_player == BRANCO else 1.0
        else:
            self._utility = 0.0

    def _switch_player(self) -> None:
        """Alterna o jogador atual entre BRANCO e PRETO."""
        self._current_player = PRETO if self._current_player == BRANCO else BRANCO

    def _opponent(self) -> str:
        """Retorna o adversário do jogador atual."""
        return PRETO if self._current_player == BRANCO else BRANCO

    def _count_pieces(self, player: str) -> int:
        """Conta as peças de ``player`` no tabuleiro."""
        return sum(1 for pos in range(BOARD_SIZE) if self._board[pos] == player)

    # ------------------------------------------------------------------
    # Cópia
    # ------------------------------------------------------------------

    def copy(self) -> TrilhaState:
        """
        Retorna uma cópia independente do estado.

        Usada pelo algoritmo de busca para explorar ramos sem modificar
        o estado original.

        Returns:
            Nova instância de :class:`TrilhaState` com os mesmos dados.
        """
        new: TrilhaState = object.__new__(TrilhaState)
        new._board = self._board.copy()
        new._current_player = self._current_player
        new._pieces_placed = self._pieces_placed.copy()
        new._must_eat = self._must_eat
        new._utility = self._utility
        new.move_count = self.move_count
        new.last_move = self.last_move
        return new

    # ------------------------------------------------------------------
    # Comparação e hashing
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, TrilhaState):
            return NotImplemented
        return self._board == other._board

    def __hash__(self) -> int:
        return hash(tuple(self._board))

    # ------------------------------------------------------------------
    # Representação visual
    # ------------------------------------------------------------------

    def __str__(self) -> str:
        """Representação visual do tabuleiro no terminal.

        Casas vazias exibem o número da posição (1-based).
        Casas ocupadas exibem B (branco) ou P (preto).
        Os separadores se ajustam dinamicamente para manter o alinhamento.
        """

        def c(pos: int) -> str:
            """Char ou número 1-based para a posição."""
            piece = self._board[pos]
            return piece if piece != VAZIO else str(pos + 1)

        def e(pos: int) -> int:
            """Largura extra (além de 1 char) do display da posição."""
            return len(c(pos)) - 1

        lines = [
            f"{c(0)}{'-' * (13 - e(0))}{c(1)}{'-' * (13 - e(1))}{c(2)}",
            f"|     {c(8)}{'-' * (7 - e(8))}{c(9)}{'-' * (7 - e(9))}{c(10)}{' ' * (5 - e(10))}|",
            f"|     |   {c(16)}{'-' * (3 - e(16))}{c(17)}{'-' * (3 - e(17))}{c(18)}{' ' * (3 - e(18))}|     |",
            f"{c(7)}{'-' * (5 - e(7))}{c(15)}{'-' * (3 - e(15))}{c(23)}{' ' * (7 - e(23))}{c(19)}{'-' * (3 - e(19))}{c(11)}{'-' * (5 - e(11))}{c(3)}",
            f"|     |   {c(22)}{'-' * (3 - e(22))}{c(21)}{'-' * (3 - e(21))}{c(20)}{' ' * (3 - e(20))}|     |",
            f"|     {c(14)}{'-' * (7 - e(14))}{c(13)}{'-' * (7 - e(13))}{c(12)}{' ' * (5 - e(12))}|",
            f"{c(6)}{'-' * (13 - e(6))}{c(5)}{'-' * (13 - e(5))}{c(4)}",
        ]
        return "\n".join(lines)

    @staticmethod
    def print_template() -> str:
        """Retorna o template com numeração das casas (1-based) para exibição."""
        return (
            "--------NUMERO DAS CASAS--------\n"
            "1--------------2---------------3\n"
            "|     9--------10--------11    |\n"
            "|     |   17---18---19   |     |\n"
            "8----16---24        20---12----4\n"
            "|     |   23---22---21   |     |\n"
            "|     15-------14--------13    |\n"
            "7--------------6---------------5"
        )
