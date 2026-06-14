"""
Constantes globais do jogo Trilha (Nine Men's Morris).

Este módulo centraliza todas as constantes usadas no jogo:
jogadores, dimensões do tabuleiro, adjacências e definições de trinças (mills).

Layout do tabuleiro (índices internos 0-based):

    0 --------- 1 --------- 2
    |           |           |
    |   8 ----- 9 ----- 10  |
    |   |       |       |   |
    |   |  16--17--18   |   |
    7--15--23       19--11--3
    |   |  22--21--20   |   |
    |   |       |       |   |
    |   14-----13-----12    |
    |           |           |
    6 --------- 5 --------- 4

Numeração exibida ao usuário (1-based):

    1--------------2---------------3
    |     9--------10--------11    |
    |     |   17---18---19   |     |
    8----16---24        20---12----4
    |     |   23---22---21   |     |
    |     15-------14--------13    |
    7--------------6---------------5
"""

from typing import Final

# ---------------------------------------------------------------------------
# Representações de jogadores e estado do tabuleiro
# ---------------------------------------------------------------------------

BRANCO: Final[str] = "B"
"""Peça branca (jogador humano)."""

PRETO: Final[str] = "P"
"""Peça preta (IA)."""

VAZIO: Final[str] = "O"
"""Casa vazia do tabuleiro."""

# ---------------------------------------------------------------------------
# Dimensões e limites do jogo
# ---------------------------------------------------------------------------

BOARD_SIZE: Final[int] = 24
"""Número de casas no tabuleiro."""

MAX_PIECES: Final[int] = 9
"""Número máximo de peças por jogador."""

MIN_PIECES_TO_PLAY: Final[int] = 3
"""Número mínimo de peças para continuar jogando."""

MAX_MOVES_WITHOUT_CAPTURE: Final[int] = 6
"""Número máximo de movimentos sem captura antes de declarar empate."""

# ---------------------------------------------------------------------------
# Grafo de adjacências
# ---------------------------------------------------------------------------

ADJACENCY: Final[list[frozenset[int]]] = [
    frozenset({1, 7}),            # 0
    frozenset({0, 2, 9}),         # 1
    frozenset({1, 3}),            # 2
    frozenset({2, 4, 11}),        # 3
    frozenset({3, 5}),            # 4
    frozenset({4, 6, 13}),        # 5
    frozenset({5, 7}),            # 6
    frozenset({0, 6, 15}),        # 7
    frozenset({9, 15}),           # 8
    frozenset({1, 8, 10, 17}),    # 9
    frozenset({9, 11}),           # 10
    frozenset({3, 10, 12, 19}),   # 11
    frozenset({11, 13}),          # 12
    frozenset({5, 12, 14, 21}),   # 13
    frozenset({13, 15}),          # 14
    frozenset({7, 8, 14, 23}),    # 15
    frozenset({17, 23}),          # 16
    frozenset({9, 16, 18}),       # 17
    frozenset({17, 19}),          # 18
    frozenset({11, 18, 20}),      # 19
    frozenset({19, 21}),          # 20
    frozenset({13, 20, 22}),      # 21
    frozenset({21, 23}),          # 22
    frozenset({15, 16, 22}),      # 23
]
"""
Lista de adjacências do tabuleiro.
ADJACENCY[i] é o conjunto de posições vizinhas da casa i.
"""

# ---------------------------------------------------------------------------
# Trinças (mills) — 3 peças em linha formam uma trinca
# ---------------------------------------------------------------------------

MILLS: Final[tuple[tuple[int, int, int], ...]] = (
    # Anel externo
    (0, 1, 2),
    (2, 3, 4),
    (4, 5, 6),
    (6, 7, 0),
    # Anel médio
    (8, 9, 10),
    (10, 11, 12),
    (12, 13, 14),
    (14, 15, 8),
    # Anel interno
    (16, 17, 18),
    (18, 19, 20),
    (20, 21, 22),
    (22, 23, 16),
    # Conexões radiais (spokes)
    (1, 9, 17),
    (3, 11, 19),
    (5, 13, 21),
    (7, 15, 23),
)
"""
Todas as 16 trinças possíveis no tabuleiro.
Cada tripla representa três posições que formam uma linha.
"""

MILLS_BY_POSITION: Final[dict[int, tuple[tuple[int, int, int], ...]]] = {
    i: tuple(mill for mill in MILLS if i in mill)
    for i in range(BOARD_SIZE)
}
"""
Trinças pré-indexadas por posição para verificação eficiente O(1).
MILLS_BY_POSITION[i] lista todas as trinças que passam pela posição i.
"""
