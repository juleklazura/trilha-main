"""
Modelo de movimento do jogo Trilha.

Substitui o ``XYLocation`` da biblioteca AIMA por um dataclass
idiomático Python, imutável e com semântica clara.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Move:
    """
    Representa um movimento no jogo Trilha.

    Um movimento é definido por uma posição de origem e uma de destino.
    Quando ``origin == -1``, o movimento é uma **colocação** de peça
    (fase inicial) ou uma **remoção** de peça adversária (após trinca).

    Attributes:
        origin: Índice da casa de origem (0-23), ou -1 para colocação/remoção.
        destination: Índice da casa de destino (0-23).

    Examples:
        >>> Move(origin=-1, destination=5)   # coloca peça na casa 6
        Move(origin=-1, destination=5)
        >>> Move(origin=3, destination=4)    # move da casa 4 para a 5
        Move(origin=3, destination=4)
    """

    origin: int
    destination: int

    def is_placement(self) -> bool:
        """Retorna True se é jogada de colocação ou remoção (origin == -1)."""
        return self.origin == -1

    def __str__(self) -> str:
        """Representação legível com numeração 1-based para o usuário."""
        if self.origin == -1:
            return f"→ casa {self.destination + 1}"
        return f"casa {self.origin + 1} → casa {self.destination + 1}"

    def __repr__(self) -> str:
        return f"Move(origin={self.origin}, destination={self.destination})"
