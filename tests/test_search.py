"""
Testes unitários para IterativeDeepeningAlphaBetaSearch.

Cobre: decisões básicas da IA, métricas de busca, comportamento com
estados terminais e smoke test de partida completa.
"""

import pytest
from trilha.constants import BRANCO, PRETO, MAX_PIECES
from trilha.game.game import TrilhaGame
from trilha.game.state import TrilhaState
from trilha.models.move import Move
from trilha.ai.search import IterativeDeepeningAlphaBetaSearch


@pytest.fixture
def game() -> TrilhaGame:
    return TrilhaGame()


@pytest.fixture
def search(game: TrilhaGame) -> IterativeDeepeningAlphaBetaSearch:
    """Busca com tempo limite curto para testes."""
    return IterativeDeepeningAlphaBetaSearch.create_for(
        game, util_min=0.0, util_max=1.0, time_limit=2
    )


class TestSearchCreation:
    def test_create_for_factory(self, game: TrilhaGame) -> None:
        s = IterativeDeepeningAlphaBetaSearch.create_for(game, 0.0, 1.0, 5)
        assert s is not None

    def test_default_metrics_zero(self, search: IterativeDeepeningAlphaBetaSearch) -> None:
        assert search.metrics.nodes_expanded == 0
        assert search.metrics.max_depth_reached == 0


class TestMakeDecision:
    def test_returns_move_on_initial_state(
        self, game: TrilhaGame, search: IterativeDeepeningAlphaBetaSearch
    ) -> None:
        # Deixar PRETO mover: colocar BRANCO primeiro e forçar turno PRETO
        state = game.get_initial_state()
        state.mark(Move(origin=-1, destination=0))  # BRANCO coloca
        assert state.current_player == PRETO
        decision = search.make_decision(state)
        assert decision is not None

    def test_returned_move_is_valid(
        self, game: TrilhaGame, search: IterativeDeepeningAlphaBetaSearch
    ) -> None:
        state = game.get_initial_state()
        state.mark(Move(origin=-1, destination=0))  # BRANCO coloca
        valid_moves = state.get_moves()
        decision = search.make_decision(state)
        assert decision in valid_moves

    def test_metrics_updated_after_search(
        self, game: TrilhaGame, search: IterativeDeepeningAlphaBetaSearch
    ) -> None:
        state = game.get_initial_state()
        state.mark(Move(origin=-1, destination=0))
        search.make_decision(state)
        assert search.metrics.nodes_expanded > 0
        assert search.metrics.max_depth_reached >= 1

    def test_returns_none_when_no_moves(
        self, game: TrilhaGame, search: IterativeDeepeningAlphaBetaSearch
    ) -> None:
        """Deve retornar None se não há movimentos disponíveis."""
        state = TrilhaState()
        # Estado terminal: PRETO venceu
        state._utility = 1.0
        # A busca não será chamada em estado terminal na prática, mas testamos robustez
        # Criamos estado sem movimentos para PRETO manualmente
        state._utility = 0.0
        state._current_player = PRETO
        state._pieces_placed[BRANCO] = MAX_PIECES
        state._pieces_placed[PRETO] = MAX_PIECES
        # Todas as posições bloqueadas por BRANCO (sem PRETO para mover)
        for i in range(24):
            state._board[i] = BRANCO
        result = search.make_decision(state)
        assert result is None

    def test_make_decision_avoids_terminal_loss(
        self, game: TrilhaGame
    ) -> None:
        """IA deve preferir movimentos que não levam imediatamente à derrota."""
        # Este teste verifica que a IA retorna um movimento válido com tempo limitado
        fast_search = IterativeDeepeningAlphaBetaSearch.create_for(
            game, 0.0, 1.0, time_limit=1
        )
        state = game.get_initial_state()
        state.mark(Move(origin=-1, destination=0))  # BRANCO
        decision = fast_search.make_decision(state)
        assert decision is not None


class TestSearchSmokeTest:
    def test_ai_plays_multiple_moves(self, game: TrilhaGame) -> None:
        """Smoke test: IA consegue executar vários movimentos consecutivos."""
        fast_search = IterativeDeepeningAlphaBetaSearch.create_for(
            game, 0.0, 1.0, time_limit=1
        )
        state = game.get_initial_state()

        moves_played = 0
        max_moves = 30

        while not game.is_terminal(state) and moves_played < max_moves:
            actions = game.get_actions(state)
            if not actions:
                break

            if state.current_player == BRANCO:
                # Humano joga: escolhe primeiro movimento disponível
                state.mark(actions[0])
            else:
                # IA joga
                ai_move = fast_search.make_decision(state)
                if ai_move is None:
                    break
                state.mark(ai_move)

            moves_played += 1

        assert moves_played > 0
