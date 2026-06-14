"""
Busca Minimax com Alpha-Beta e aprofundamento iterativo com limite de tempo.

Substitui ``IterativeDeepeningAlphaBetaSearch.java`` sem depender da biblioteca AIMA.

Algoritmo:
    1. Começa com profundidade 1 e incrementa a cada iteração (aprofundamento iterativo).
    2. Em cada nível, explora todos os movimentos com Alpha-Beta prunning.
    3. Mantém os movimentos ordenados pelo valor da iteração anterior.
    4. Para ao atingir o tempo limite, profundidade máxima, ou quando todos
       os estados folha são terminais (sem uso de heurística).

Referências:
    Ruediger Lunde — Iterative Deepening Alpha-Beta Search (base do algoritmo Java).
"""

from __future__ import annotations

import time
import logging
from dataclasses import dataclass, field
from typing import Optional

from trilha.game.game import TrilhaGame
from trilha.game.state import TrilhaState
from trilha.models.move import Move
from trilha.ai.heuristic import Heuristic

logger = logging.getLogger(__name__)

# Profundidade máxima de busca (mantida igual ao Java original)
MAX_DEPTH_LIMIT: int = 7


# ---------------------------------------------------------------------------
# Estruturas auxiliares
# ---------------------------------------------------------------------------


@dataclass
class SearchMetrics:
    """Métricas coletadas durante a busca para diagnóstico."""

    nodes_expanded: int = 0
    """Total de nós avaliados."""

    max_depth_reached: int = 0
    """Maior profundidade atingida na busca."""

    def update(self, depth: int) -> None:
        """Atualiza nós expandidos e profundidade máxima."""
        self.nodes_expanded += 1
        if depth > self.max_depth_reached:
            self.max_depth_reached = depth


class _Timer:
    """Cronômetro simples para controle de tempo de busca."""

    def __init__(self, max_seconds: int) -> None:
        self._duration: float = float(max_seconds)
        self._start: float = 0.0

    def start(self) -> None:
        """Inicia o cronômetro."""
        self._start = time.monotonic()

    def timeout_occurred(self) -> bool:
        """Retorna True se o tempo limite foi excedido."""
        return time.monotonic() > self._start + self._duration


class _ActionStore:
    """
    Armazena movimentos ordenados decrescentemente por valor de utilidade.

    Equivalente ao ``ActionStore`` privado do Java original.
    """

    def __init__(self) -> None:
        self.actions: list[Move] = []
        self.util_values: list[float] = []

    def add(self, action: Move, util_value: float) -> None:
        """Insere a ação na posição correta (ordem decrescente de utilidade)."""
        idx = 0
        while idx < len(self.actions) and util_value <= self.util_values[idx]:
            idx += 1
        self.actions.insert(idx, action)
        self.util_values.insert(idx, util_value)

    def __len__(self) -> int:
        return len(self.actions)


# ---------------------------------------------------------------------------
# Algoritmo principal
# ---------------------------------------------------------------------------


class IterativeDeepeningAlphaBetaSearch:
    """
    Busca Minimax com Alpha-Beta e aprofundamento iterativo com limite de tempo.

    O maximizador é **PRETO** (IA); o minimizador é **BRANCO** (humano).
    A busca parte de profundidade 1 e incrementa até atingir o tempo limite
    ou a profundidade máxima (:data:`MAX_DEPTH_LIMIT`).

    Attributes:
        util_min: Menor utilidade possível (derrota).
        util_max: Maior utilidade possível (vitória).
        metrics: Métricas da última busca.
        log_enabled: Habilita log detalhado por profundidade.
    """

    def __init__(
        self,
        game: TrilhaGame,
        util_min: float,
        util_max: float,
        time_limit: int,
    ) -> None:
        """
        Args:
            game: Instância do jogo.
            util_min: Utilidade mínima (pior caso).
            util_max: Utilidade máxima (melhor caso).
            time_limit: Limite de tempo em segundos.
        """
        self._game = game
        self.util_min = util_min
        self.util_max = util_max
        self._timer = _Timer(time_limit)
        self._curr_depth_limit: int = 0
        self._heuristic_used: bool = False
        self._heuristic: Heuristic = Heuristic()
        self.metrics: SearchMetrics = SearchMetrics()
        self.log_enabled: bool = False

    @classmethod
    def create_for(
        cls,
        game: TrilhaGame,
        util_min: float,
        util_max: float,
        time_limit: int,
    ) -> IterativeDeepeningAlphaBetaSearch:
        """
        Método de fábrica para criar a busca (equivalente ao ``createFor`` Java).

        Args:
            game: Instância do jogo.
            util_min: Utilidade mínima.
            util_max: Utilidade máxima.
            time_limit: Limite de tempo em segundos.

        Returns:
            Nova instância de :class:`IterativeDeepeningAlphaBetaSearch`.
        """
        return cls(game, util_min, util_max, time_limit)

    def make_decision(self, state: TrilhaState) -> Optional[Move]:
        """
        Determina o melhor movimento para o jogador atual usando aprofundamento iterativo.

        Executa pelo menos uma iteração com profundidade 1 e continua aprofundando
        enquanto houver tempo e estados não-terminais para explorar.

        Args:
            state: Estado atual do jogo (deve ser o turno do jogador IA).

        Returns:
            Melhor :class:`~trilha.models.move.Move` encontrado,
            ou None se não houver movimentos disponíveis.
        """
        self.metrics = SearchMetrics()
        actions = self._game.get_actions(state)

        if not actions:
            logger.warning("Nenhum movimento disponível para a IA.")
            return None

        results: list[Move] = list(actions)
        self._timer.start()
        self._curr_depth_limit = 0

        # do-while equivalente: executa pelo menos uma vez (depth 1)
        while True:
            if self._curr_depth_limit <= MAX_DEPTH_LIMIT:
                self._curr_depth_limit += 1
            else:
                break

            self._heuristic_used = False
            new_results = _ActionStore()

            for action in results:
                value = self._min_value(
                    self._game.get_result(state, action),
                    float("-inf"),
                    float("inf"),
                    1,
                )
                if self._timer.timeout_occurred():
                    break
                new_results.add(action, value)

                if self.log_enabled:
                    logger.debug(
                        "depth=%d  action=%s  value=%.4f",
                        self._curr_depth_limit,
                        action,
                        value,
                    )

            if len(new_results) > 0:
                results = new_results.actions
                if not self._timer.timeout_occurred():
                    if self._has_safe_winner(new_results.util_values[0]):
                        break
                    if len(new_results) > 1 and self._is_significantly_better(
                        new_results.util_values[0], new_results.util_values[1]
                    ):
                        break

            if self._timer.timeout_occurred() or not self._heuristic_used:
                break

        best = results[0] if results else None
        logger.info(
            "IA: melhor jogada=%s | nós=%d | profundidade=%d",
            best,
            self.metrics.nodes_expanded,
            self.metrics.max_depth_reached,
        )
        return best

    # ------------------------------------------------------------------
    # Minimax Alpha-Beta
    # ------------------------------------------------------------------

    def _max_value(
        self, state: TrilhaState, alpha: float, beta: float, depth: int
    ) -> float:
        """
        Calcula o valor máximo para o nó (perspectiva do maximizador — PRETO).

        Args:
            state: Estado atual.
            alpha: Melhor valor garantido para o maximizador.
            beta: Melhor valor garantido para o minimizador.
            depth: Profundidade atual.

        Returns:
            Valor de utilidade/heurística do nó.
        """
        self.metrics.update(depth)

        if (
            self._game.is_terminal(state)
            or depth >= self._curr_depth_limit
            or self._timer.timeout_occurred()
        ):
            return self._eval(state)

        value = float("-inf")
        for action in self._game.get_actions(state):
            child = self._game.get_result(state, action)
            value = max(value, self._min_value(child, alpha, beta, depth + 1))
            if value >= beta:
                return value  # poda beta
            alpha = max(alpha, value)

        return value

    def _min_value(
        self, state: TrilhaState, alpha: float, beta: float, depth: int
    ) -> float:
        """
        Calcula o valor mínimo para o nó (perspectiva do minimizador — BRANCO).

        Args:
            state: Estado atual.
            alpha: Melhor valor garantido para o maximizador.
            beta: Melhor valor garantido para o minimizador.
            depth: Profundidade atual.

        Returns:
            Valor de utilidade/heurística do nó.
        """
        self.metrics.update(depth)

        if (
            self._game.is_terminal(state)
            or depth >= self._curr_depth_limit
            or self._timer.timeout_occurred()
        ):
            return self._eval(state)

        value = float("inf")
        for action in self._game.get_actions(state):
            child = self._game.get_result(state, action)
            value = min(value, self._max_value(child, alpha, beta, depth + 1))
            if value <= alpha:
                return value  # poda alpha
            beta = min(beta, value)

        return value

    def _eval(self, state: TrilhaState) -> float:
        """
        Avalia o estado: retorna utilidade real (terminal) ou heurística (não-terminal).

        Args:
            state: Estado a avaliar.

        Returns:
            Valor numérico de avaliação.
        """
        if self._game.is_terminal(state):
            return self._game.get_utility(state, state.current_player)

        self._heuristic_used = True
        return self._heuristic.evaluate(state)

    # ------------------------------------------------------------------
    # Critérios de parada da iteração
    # ------------------------------------------------------------------

    def _has_safe_winner(self, result_utility: float) -> bool:
        """
        Retorna True se o valor indica um vencedor certo (atinge limite de utilidade).

        Args:
            result_utility: Valor de utilidade do melhor movimento.

        Returns:
            True se a busca pode parar com segurança.
        """
        return result_utility <= self.util_min or result_utility >= self.util_max

    def _is_significantly_better(self, new_utility: float, old_utility: float) -> bool:
        """
        Retorna True se o primeiro valor é significativamente melhor que o segundo.

        Implementação base retorna sempre False (equivalente ao Java original).
        Pode ser sobrescrita para critérios de parada mais agressivos.

        Args:
            new_utility: Utilidade do melhor movimento.
            old_utility: Utilidade do segundo melhor.

        Returns:
            False (padrão).
        """
        return False
