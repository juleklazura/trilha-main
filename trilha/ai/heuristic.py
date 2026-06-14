"""
Função heurística para avaliação de estados do jogo Trilha.

Substitui ``Heuristica.java`` com as seguintes melhorias:
- Eliminação do estado/ação guardados no construtor (causa de avaliações incorretas
  em profundidades > 1 no Java original).
- Uso de ``state.last_move`` para detectar trincas recém-formadas de forma correta
  em qualquer profundidade da árvore de busca.
- Separação clara das responsabilidades por fator.

Os fatores e pesos são mantidos idênticos ao original para preservar o comportamento
da IA:

    Fase 0 (colocação): 18·F1 + 1·F3 + 9·F4
    Fase 1 (movimento): 14·F1 + 10·F3 + 11·F4 + 1086·F8
    Fase 2 (endgame):   16·F1 + 1190·F8

    Todos multiplicados por 0.0008 para normalização.

Convenção de sinal: positivo → bom para PRETO (maximizador);
                   negativo → bom para BRANCO (minimizador).
"""

from __future__ import annotations

import logging
from enum import IntEnum

from trilha.constants import (
    BRANCO,
    PRETO,
    VAZIO,
    BOARD_SIZE,
    MIN_PIECES_TO_PLAY,
    ADJACENCY,
    MILLS_BY_POSITION,
)
from trilha.game.state import TrilhaState

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Fases do jogo
# ---------------------------------------------------------------------------


class GamePhase(IntEnum):
    """Fases do jogo Trilha."""

    PLACEMENT = 0
    """Fase de colocação: ambos os jogadores ainda estão colocando peças."""

    MOVEMENT = 1
    """Fase de movimento: todos colocaram 9 peças; movem pelas adjacências."""

    ENDGAME = 2
    """Fase final (voo): algum jogador tem apenas 3 peças; pode voar."""


# ---------------------------------------------------------------------------
# Pesos heurísticos por fase (mantidos idênticos ao Java original)
# ---------------------------------------------------------------------------

_FACTOR_1_WEIGHTS: tuple[int, int, int] = (18, 14, 16)
"""Fator 1: detecção de trinca fechada pelo adversário."""

_FACTOR_3_WEIGHTS: tuple[int, int, int] = (1, 10, 0)
"""Fator 3: diferença de peças com mobilidade bloqueada."""

_FACTOR_4_WEIGHTS: tuple[int, int, int] = (9, 11, 0)
"""Fator 4: diferença no número de peças no tabuleiro."""

_FACTOR_8_WEIGHTS: tuple[int, int, int] = (0, 1086, 1190)
"""Fator 8: indicador de configuração vencedora geral."""

_NORMALIZATION: float = 0.0008
"""Fator de normalização para manter os valores heurísticos no intervalo (-1, 1)."""


# ---------------------------------------------------------------------------
# Heurística principal
# ---------------------------------------------------------------------------


class Heuristic:
    """
    Avaliador heurístico de estados não-terminais do jogo Trilha.

    Combina quatro fatores ponderados de acordo com a fase atual do jogo
    para estimar qual jogador tem vantagem em um dado estado.

    A fase pode ser definida manualmente via :meth:`set_phase` (pela CLI)
    ou detectada automaticamente a partir do estado durante a busca IA.

    Attributes:
        phase: Fase atual do jogo.
    """

    def __init__(self, phase: GamePhase = GamePhase.PLACEMENT) -> None:
        """
        Args:
            phase: Fase inicial do jogo.
        """
        self.phase: GamePhase = phase

    def set_phase(self, phase: GamePhase | int) -> None:
        """
        Define a fase do jogo manualmente.

        Args:
            phase: Nova fase (:class:`GamePhase` ou inteiro 0/1/2).
        """
        self.phase = GamePhase(phase)

    def evaluate(self, state: TrilhaState) -> float:
        """
        Calcula o valor heurístico de um estado não-terminal.

        A fase é atualizada automaticamente com base nas contagens de peças,
        sobrepondo a fase definida manualmente quando necessário.

        Args:
            state: Estado a avaliar.

        Returns:
            Valor heurístico no intervalo aproximado (-1, 1).
            Positivo = vantagem PRETO; negativo = vantagem BRANCO.
        """
        counts = state.count_pieces_on_board()
        if (
            counts[BRANCO] == MIN_PIECES_TO_PLAY
            or counts[PRETO] == MIN_PIECES_TO_PLAY
        ):
            self.phase = GamePhase.ENDGAME

        f1 = self._factor_1_mill_closed(state)
        f3 = self._factor_3_blocked_pieces(state)
        f4 = self._factor_4_piece_difference(state)

        phase_idx = int(self.phase)

        if self.phase == GamePhase.PLACEMENT:
            raw = (
                _FACTOR_1_WEIGHTS[phase_idx] * f1
                + _FACTOR_3_WEIGHTS[phase_idx] * f3
                + _FACTOR_4_WEIGHTS[phase_idx] * f4
            )
        elif self.phase == GamePhase.MOVEMENT:
            f8 = self._factor_8_winning_config(f1, f3, f4)
            raw = (
                _FACTOR_1_WEIGHTS[phase_idx] * f1
                + _FACTOR_3_WEIGHTS[phase_idx] * f3
                + _FACTOR_4_WEIGHTS[phase_idx] * f4
                + _FACTOR_8_WEIGHTS[phase_idx] * f8
            )
        else:  # ENDGAME
            f8 = self._factor_8_winning_config(f1, f3, f4)
            raw = (
                _FACTOR_1_WEIGHTS[phase_idx] * f1
                + _FACTOR_8_WEIGHTS[phase_idx] * f8
            )

        return raw * _NORMALIZATION

    # ------------------------------------------------------------------
    # Fatores individuais
    # ------------------------------------------------------------------

    def _factor_1_mill_closed(self, state: TrilhaState) -> int:
        """
        Detecta se o último movimento fechou uma trinca do adversário.

        Retorna -1 se o adversário do jogador atual formou uma trinca no
        último lance (mau sinal para o jogador atual); 0 caso contrário.

        **Melhoria em relação ao Java original**: o Java avaliava o estado
        *antes* da ação com a ação sendo considerada (no contexto do loop
        externo de makeDecision), o que causava avaliações incorretas em
        profundidades > 1. Aqui usamos ``state.last_move`` que está sempre
        atualizado para qualquer profundidade.

        Args:
            state: Estado a avaliar (contém ``last_move``).

        Returns:
            -1 se o adversário formou trinca; 0 caso contrário.
        """
        if state.last_move is None:
            return 0

        dest = state.last_move.destination

        # Quem aplicou o último movimento é o adversário do jogador atual
        last_player = PRETO if state.current_player == BRANCO else BRANCO

        for mill in MILLS_BY_POSITION[dest]:
            if all(state.get_board(p) == last_player for p in mill):
                return -1

        return 0

    def _factor_3_blocked_pieces(self, state: TrilhaState) -> int:
        """
        Calcula a diferença de "pressão de bloqueio" entre os jogadores.

        Para cada casa ocupada, conta quantas casas adjacentes pertencem a
        cada jogador. Diferença PRETO - BRANCO: positivo favorece PRETO.

        Isso aproxima a mobilidade relativa dos jogadores, penalizando quem
        tem mais peças "cercadas" pelo adversário.

        Args:
            state: Estado a avaliar.

        Returns:
            Diferença (cont_preto - cont_branco).
        """
        cont_branco = 0
        cont_preto = 0

        for i in range(BOARD_SIZE):
            if state.get_board(i) != VAZIO:
                for adj in ADJACENCY[i]:
                    piece = state.get_board(adj)
                    if piece == BRANCO:
                        cont_branco += 1
                    elif piece == PRETO:
                        cont_preto += 1

        return cont_preto - cont_branco

    def _factor_4_piece_difference(self, state: TrilhaState) -> int:
        """
        Diferença no número de peças no tabuleiro: PRETO − BRANCO.

        Positivo → PRETO tem mais peças (vantagem numérica).

        Args:
            state: Estado a avaliar.

        Returns:
            Diferença de peças (PRETO - BRANCO).
        """
        counts = state.count_pieces_on_board()
        return counts[PRETO] - counts[BRANCO]

    @staticmethod
    def _factor_8_winning_config(f1: int, f3: int, f4: int) -> int:
        """
        Indicador de configuração vencedora combinando fatores 1, 3 e 4.

        Args:
            f1: Resultado do fator 1.
            f3: Resultado do fator 3.
            f4: Resultado do fator 4.

        Returns:
            1 se soma positiva (PRETO lidera), -1 se negativa (BRANCO lidera), 0 se neutro.
        """
        total = f1 + f3 + f4
        if total > 0:
            return 1
        if total < 0:
            return -1
        return 0
