"""
Regras e interface do jogo Trilha para busca adversarial.

Substitui ``TrilhaGame.java`` e elimina a dependência da biblioteca AIMA,
implementando a interface de jogo diretamente em Python.
"""

from __future__ import annotations

from trilha.constants import BRANCO, PRETO
from trilha.game.state import TrilhaState
from trilha.models.move import Move


class TrilhaGame:
    """
    Define as regras do jogo Trilha para uso com a busca adversarial.

    Fornece os métodos necessários para criar estados, gerar ações,
    aplicar transições e avaliar estados terminais.

    Esta classe é stateless: não mantém estado próprio de jogo além
    do estado inicial de referência.
    """

    def __init__(self) -> None:
        """Inicializa o jogo com o estado inicial padrão."""
        self._initial_state: TrilhaState = TrilhaState()

    def get_initial_state(self) -> TrilhaState:
        """
        Retorna uma cópia do estado inicial do jogo.

        Returns:
            Estado inicial com tabuleiro vazio e BRANCO como primeiro jogador.
        """
        return self._initial_state.copy()

    def get_players(self) -> tuple[str, str]:
        """
        Retorna os jogadores do jogo.

        Returns:
            Tupla (BRANCO, PRETO).
        """
        return (BRANCO, PRETO)

    def get_player(self, state: TrilhaState) -> str:
        """
        Retorna o jogador que deve mover no estado dado.

        Args:
            state: Estado atual do jogo.

        Returns:
            BRANCO ou PRETO.
        """
        return state.current_player

    def get_actions(self, state: TrilhaState) -> list[Move]:
        """
        Retorna a lista de ações válidas para o estado dado.

        Args:
            state: Estado atual do jogo.

        Returns:
            Lista de :class:`~trilha.models.move.Move` válidos (embaralhada).
        """
        return state.get_moves()

    def get_result(self, state: TrilhaState, action: Move) -> TrilhaState:
        """
        Aplica ``action`` a uma cópia de ``state`` e retorna o novo estado.

        O estado original **não é modificado**.

        Args:
            state: Estado atual.
            action: Ação a aplicar.

        Returns:
            Novo estado resultante da ação.
        """
        result = state.copy()
        result.mark(action)
        return result

    def is_terminal(self, state: TrilhaState) -> bool:
        """
        Verifica se o estado é terminal (jogo encerrado).

        Args:
            state: Estado a verificar.

        Returns:
            True se ``utility != 0``.
        """
        return state.utility != 0.0

    def get_utility(self, state: TrilhaState, player: str) -> float:
        """
        Retorna o valor de utilidade do estado terminal.

        Convenção:
            -  1.0 → PRETO venceu
            - -1.0 → BRANCO venceu

        Args:
            state: Estado terminal.
            player: Jogador para o qual calcular (mantido por compatibilidade).

        Raises:
            ValueError: Se o estado não é terminal.

        Returns:
            Valor de utilidade do estado.
        """
        result = state.utility
        if result == 0.0:
            raise ValueError("Estado não é terminal — utility == 0.")
        return result
