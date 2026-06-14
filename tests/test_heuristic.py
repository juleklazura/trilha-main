"""
Testes unitários para a função heurística.

Cobre: fase de colocação, fase de movimento, fase final (endgame),
detecção de trinca, diferença de peças e blocked pieces.
"""

import pytest
from trilha.constants import BRANCO, PRETO, VAZIO, MAX_PIECES
from trilha.game.state import TrilhaState
from trilha.models.move import Move
from trilha.ai.heuristic import Heuristic, GamePhase


@pytest.fixture
def heuristic() -> Heuristic:
    return Heuristic(phase=GamePhase.PLACEMENT)


def _make_state_with_board(board: dict[int, str], current_player: str = BRANCO) -> TrilhaState:
    """Cria estado com posições definidas manualmente para testes."""
    state = TrilhaState()
    state._current_player = current_player
    state._pieces_placed[BRANCO] = MAX_PIECES
    state._pieces_placed[PRETO] = MAX_PIECES
    for pos, piece in board.items():
        state._board[pos] = piece
    return state


class TestHeuristicPhaseDetection:
    def test_placement_phase_used_initially(self, heuristic: Heuristic) -> None:
        assert heuristic.phase == GamePhase.PLACEMENT

    def test_set_phase_movement(self, heuristic: Heuristic) -> None:
        heuristic.set_phase(GamePhase.MOVEMENT)
        assert heuristic.phase == GamePhase.MOVEMENT

    def test_set_phase_via_int(self, heuristic: Heuristic) -> None:
        heuristic.set_phase(2)
        assert heuristic.phase == GamePhase.ENDGAME

    def test_evaluate_auto_detects_endgame(self, heuristic: Heuristic) -> None:
        """Com apenas 3 peças PRETO, deve mudar para endgame."""
        state = _make_state_with_board(
            {0: PRETO, 1: PRETO, 2: PRETO,   # 3 peças PRETO (mínimo)
             3: BRANCO, 4: BRANCO, 5: BRANCO, 6: BRANCO}  # 4 peças BRANCO
        )
        heuristic.set_phase(GamePhase.PLACEMENT)
        heuristic.evaluate(state)
        assert heuristic.phase == GamePhase.ENDGAME


class TestHeuristicFactors:
    def test_factor_4_equal_pieces_returns_zero(self, heuristic: Heuristic) -> None:
        """Com o mesmo número de peças, diferença é zero."""
        state = _make_state_with_board({0: BRANCO, 1: PRETO})
        result = heuristic._factor_4_piece_difference(state)
        assert result == 0

    def test_factor_4_preto_advantage(self, heuristic: Heuristic) -> None:
        """PRETO com mais peças deve dar resultado positivo."""
        state = _make_state_with_board({0: PRETO, 1: PRETO, 2: BRANCO})
        result = heuristic._factor_4_piece_difference(state)
        assert result > 0

    def test_factor_4_branco_advantage(self, heuristic: Heuristic) -> None:
        """BRANCO com mais peças deve dar resultado negativo."""
        state = _make_state_with_board({0: BRANCO, 1: BRANCO, 2: PRETO})
        result = heuristic._factor_4_piece_difference(state)
        assert result < 0

    def test_factor_1_no_last_move(self, heuristic: Heuristic) -> None:
        """Sem last_move, fator 1 deve retornar 0."""
        state = TrilhaState()
        result = heuristic._factor_1_mill_closed(state)
        assert result == 0

    def test_factor_1_detects_opponent_mill(self, heuristic: Heuristic) -> None:
        """Deve retornar -1 quando o adversário fechou trinca no último lance."""
        # PRETO acaba de completar mill 0-1-2; current_player agora é BRANCO
        state = _make_state_with_board(
            {0: PRETO, 1: PRETO, 2: PRETO},
            current_player=BRANCO,
        )
        state.last_move = Move(origin=-1, destination=2)  # PRETO colocou em 2
        result = heuristic._factor_1_mill_closed(state)
        assert result == -1

    def test_factor_1_no_mill_returns_zero(self, heuristic: Heuristic) -> None:
        """Sem trinca, retorna 0."""
        state = _make_state_with_board(
            {0: PRETO, 1: PRETO, 5: BRANCO},
            current_player=BRANCO,
        )
        state.last_move = Move(origin=-1, destination=1)
        result = heuristic._factor_1_mill_closed(state)
        assert result == 0

    def test_factor_8_positive_returns_1(self, heuristic: Heuristic) -> None:
        assert heuristic._factor_8_winning_config(f1=0, f3=1, f4=2) == 1

    def test_factor_8_negative_returns_minus1(self, heuristic: Heuristic) -> None:
        assert heuristic._factor_8_winning_config(f1=-1, f3=0, f4=-1) == -1

    def test_factor_8_zero_returns_zero(self, heuristic: Heuristic) -> None:
        assert heuristic._factor_8_winning_config(f1=0, f3=0, f4=0) == 0


class TestHeuristicEvaluate:
    def test_evaluate_returns_float(self) -> None:
        h = Heuristic(phase=GamePhase.PLACEMENT)
        state = TrilhaState()
        result = h.evaluate(state)
        assert isinstance(result, float)

    def test_evaluate_symmetric_on_empty_board(self) -> None:
        """Tabuleiro vazio deve dar avaliação neutra (0)."""
        h = Heuristic(phase=GamePhase.PLACEMENT)
        state = TrilhaState()
        assert h.evaluate(state) == 0.0

    def test_evaluate_movement_phase(self) -> None:
        h = Heuristic(phase=GamePhase.MOVEMENT)
        state = _make_state_with_board(
            {0: PRETO, 1: PRETO, 2: PRETO, 3: PRETO,  # PRETO com 4
             4: BRANCO, 5: BRANCO, 6: BRANCO, 7: BRANCO}  # BRANCO com 4
        )
        result = h.evaluate(state)
        assert isinstance(result, float)

    def test_evaluate_endgame_phase(self) -> None:
        h = Heuristic(phase=GamePhase.ENDGAME)
        state = _make_state_with_board(
            {0: PRETO, 1: PRETO, 2: PRETO,       # 3 peças PRETO
             3: BRANCO, 4: BRANCO, 5: BRANCO, 6: BRANCO}
        )
        result = h.evaluate(state)
        assert isinstance(result, float)

    def test_evaluate_preto_advantage_positive(self) -> None:
        """PRETO com mais peças → valor positivo."""
        h = Heuristic(phase=GamePhase.PLACEMENT)
        state = _make_state_with_board(
            {0: PRETO, 1: PRETO, 2: PRETO, 3: PRETO,
             4: BRANCO}
        )
        assert h.evaluate(state) > 0

    def test_evaluate_branco_advantage_negative(self) -> None:
        """BRANCO com mais peças → valor negativo."""
        h = Heuristic(phase=GamePhase.PLACEMENT)
        state = _make_state_with_board(
            {0: BRANCO, 1: BRANCO, 2: BRANCO, 3: BRANCO,
             4: PRETO}
        )
        assert h.evaluate(state) < 0
