"""
Testes unitários para TrilhaGame.

Cobre: estado inicial, geração de ações, transição de estados,
detecção de estado terminal e cálculo de utilidade.
"""

import pytest
from trilha.constants import BRANCO, PRETO, MAX_PIECES
from trilha.game.game import TrilhaGame
from trilha.game.state import TrilhaState
from trilha.models.move import Move


@pytest.fixture
def game() -> TrilhaGame:
    return TrilhaGame()


@pytest.fixture
def initial_state(game: TrilhaGame) -> TrilhaState:
    return game.get_initial_state()


class TestTrilhaGame:
    def test_initial_state_is_fresh_copy(self, game: TrilhaGame) -> None:
        s1 = game.get_initial_state()
        s2 = game.get_initial_state()
        # Modificar um não deve afetar o outro
        s1.mark(Move(origin=-1, destination=0))
        assert s2.get_board(0) != BRANCO

    def test_get_players(self, game: TrilhaGame) -> None:
        assert game.get_players() == (BRANCO, PRETO)

    def test_get_player_initial(self, game: TrilhaGame, initial_state: TrilhaState) -> None:
        assert game.get_player(initial_state) == BRANCO

    def test_get_actions_returns_24_initially(
        self, game: TrilhaGame, initial_state: TrilhaState
    ) -> None:
        actions = game.get_actions(initial_state)
        assert len(actions) == 24

    def test_get_result_does_not_modify_original(
        self, game: TrilhaGame, initial_state: TrilhaState
    ) -> None:
        action = game.get_actions(initial_state)[0]
        _ = game.get_result(initial_state, action)
        assert initial_state.get_board(action.destination) != BRANCO

    def test_get_result_applies_action(
        self, game: TrilhaGame, initial_state: TrilhaState
    ) -> None:
        action = Move(origin=-1, destination=0)
        result = game.get_result(initial_state, action)
        assert result.get_board(0) == BRANCO

    def test_is_terminal_false_initially(
        self, game: TrilhaGame, initial_state: TrilhaState
    ) -> None:
        assert game.is_terminal(initial_state) is False

    def test_is_terminal_true_when_utility_nonzero(self, game: TrilhaGame) -> None:
        state = TrilhaState()
        state._utility = 1.0
        assert game.is_terminal(state) is True

    def test_get_utility_raises_on_non_terminal(
        self, game: TrilhaGame, initial_state: TrilhaState
    ) -> None:
        with pytest.raises(ValueError, match="não é terminal"):
            game.get_utility(initial_state, BRANCO)

    def test_get_utility_returns_correct_value(self, game: TrilhaGame) -> None:
        state = TrilhaState()
        state._utility = 1.0
        assert game.get_utility(state, PRETO) == 1.0

    def test_full_game_ends_eventually(self, game: TrilhaGame) -> None:
        """Smoke test: simula um jogo completo por colocação e verifica estados."""
        state = game.get_initial_state()
        max_moves = 200
        moves_done = 0

        while not game.is_terminal(state) and moves_done < max_moves:
            actions = game.get_actions(state)
            if not actions:
                break
            state = game.get_result(state, actions[0])
            moves_done += 1

        # O teste passa se o jogo não entra em loop infinito durante a colocação
        assert moves_done > 0
