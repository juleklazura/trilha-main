"""
Testes unitários para TrilhaState.

Cobre: inicialização, get_moves, mark, verificação de trinca,
contagem de peças, utilidade e cópia de estado.
"""

import pytest
from trilha.constants import BRANCO, PRETO, VAZIO, MAX_PIECES, MIN_PIECES_TO_PLAY
from trilha.game.state import TrilhaState
from trilha.models.move import Move


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def empty_state() -> TrilhaState:
    """Estado inicial vazio."""
    return TrilhaState()


@pytest.fixture
def state_after_placement() -> TrilhaState:
    """
    Estado com ambos os jogadores tendo colocado todas as 9 peças sem formar trinças.

    Posições escolhidas para não gerar nenhuma trinca:
        BRANCO: 0,2,4,6,8,10,12,14,16  (posições pares 0-16)
        PRETO:  1,3,5,7,9,11,13,15,18  (18 em vez de 17 evita mill 1-9-17)

    Com esta distribuição, BRANCO (posição 16) tem movimentos válidos para 17 e 23.
    """
    state = TrilhaState()
    # Configura diretamente para evitar trinças durante a sequência de colocação
    state._pieces_placed = {BRANCO: MAX_PIECES, PRETO: MAX_PIECES}
    for pos in [0, 2, 4, 6, 8, 10, 12, 14, 16]:
        state._board[pos] = BRANCO
    for pos in [1, 3, 5, 7, 9, 11, 13, 15, 18]:
        state._board[pos] = PRETO
    state._current_player = BRANCO
    return state


# ---------------------------------------------------------------------------
# Inicialização
# ---------------------------------------------------------------------------


class TestInitialization:
    def test_board_starts_empty(self, empty_state: TrilhaState) -> None:
        for pos in range(24):
            assert empty_state.get_board(pos) == VAZIO

    def test_first_player_is_branco(self, empty_state: TrilhaState) -> None:
        assert empty_state.current_player == BRANCO

    def test_utility_starts_zero(self, empty_state: TrilhaState) -> None:
        assert empty_state.utility == 0.0

    def test_must_eat_starts_false(self, empty_state: TrilhaState) -> None:
        assert empty_state.must_eat is False

    def test_pieces_placed_starts_zero(self, empty_state: TrilhaState) -> None:
        assert empty_state.pieces_placed(BRANCO) == 0
        assert empty_state.pieces_placed(PRETO) == 0

    def test_move_count_starts_zero(self, empty_state: TrilhaState) -> None:
        assert empty_state.move_count == 0


# ---------------------------------------------------------------------------
# Fase de colocação
# ---------------------------------------------------------------------------


class TestPlacementPhase:
    def test_get_moves_returns_24_empty_positions(self, empty_state: TrilhaState) -> None:
        moves = empty_state.get_moves()
        assert len(moves) == 24
        assert all(m.origin == -1 for m in moves)

    def test_placing_piece_updates_board(self, empty_state: TrilhaState) -> None:
        empty_state.mark(Move(origin=-1, destination=0))
        assert empty_state.get_board(0) == BRANCO

    def test_placing_piece_switches_player(self, empty_state: TrilhaState) -> None:
        empty_state.mark(Move(origin=-1, destination=0))
        assert empty_state.current_player == PRETO

    def test_placing_piece_increments_placed_count(self, empty_state: TrilhaState) -> None:
        empty_state.mark(Move(origin=-1, destination=0))
        assert empty_state.pieces_placed(BRANCO) == 1

    def test_invalid_move_is_ignored(self, empty_state: TrilhaState) -> None:
        # Posição 0 já ocupada → segundo mark na mesma posição deve ser ignorado
        empty_state.mark(Move(origin=-1, destination=0))
        player_before = empty_state.current_player
        empty_state.mark(Move(origin=-1, destination=0))  # destino não vazio
        assert empty_state.current_player == player_before

    def test_moves_decrease_after_placement(self, empty_state: TrilhaState) -> None:
        empty_state.mark(Move(origin=-1, destination=5))
        # PRETO now moves
        assert len(empty_state.get_moves()) == 23

    def test_available_moves_exclude_occupied_positions(self, empty_state: TrilhaState) -> None:
        empty_state.mark(Move(origin=-1, destination=0))
        preto_moves = empty_state.get_moves()
        destinations = {m.destination for m in preto_moves}
        assert 0 not in destinations


# ---------------------------------------------------------------------------
# Verificação de trinca (mill)
# ---------------------------------------------------------------------------


class TestMillDetection:
    def test_no_mill_on_empty_board(self, empty_state: TrilhaState) -> None:
        # Coloca 2 peças no anel externo (posições 0 e 1) sem completar trinca
        empty_state.mark(Move(origin=-1, destination=0))  # BRANCO
        empty_state.mark(Move(origin=-1, destination=10)) # PRETO (longe)
        assert empty_state.must_eat is False

    def test_mill_detected_outer_ring(self) -> None:
        """Mill no anel externo: posições 0-1-2."""
        state = TrilhaState()
        # Colocar BRANCO em 0, 1, 2 intercalando PRETO em posições neutras
        state.mark(Move(origin=-1, destination=0))   # BRANCO
        state.mark(Move(origin=-1, destination=16))  # PRETO
        state.mark(Move(origin=-1, destination=1))   # BRANCO
        state.mark(Move(origin=-1, destination=17))  # PRETO
        state.mark(Move(origin=-1, destination=2))   # BRANCO → trinca 0-1-2
        assert state.must_eat is True

    def test_mill_triggers_must_eat(self) -> None:
        """Após trinca, jogador deve capturar."""
        state = TrilhaState()
        state.mark(Move(origin=-1, destination=0))   # BRANCO
        state.mark(Move(origin=-1, destination=16))  # PRETO
        state.mark(Move(origin=-1, destination=1))   # BRANCO
        state.mark(Move(origin=-1, destination=17))  # PRETO
        state.mark(Move(origin=-1, destination=2))   # BRANCO → trinca
        # Agora BRANCO deve capturar peça PRETO (jogador continua sendo BRANCO)
        assert state.current_player == BRANCO
        assert state.must_eat is True

    def test_eating_opponent_piece(self) -> None:
        """Captura de peça adversária remove-a do tabuleiro."""
        state = TrilhaState()
        state.mark(Move(origin=-1, destination=0))   # BRANCO
        state.mark(Move(origin=-1, destination=16))  # PRETO
        state.mark(Move(origin=-1, destination=1))   # BRANCO
        state.mark(Move(origin=-1, destination=17))  # PRETO
        state.mark(Move(origin=-1, destination=2))   # BRANCO → trinca

        preto_pos = 16  # posição de uma peça PRETO
        state.mark(Move(origin=-1, destination=preto_pos))  # captura
        assert state.get_board(preto_pos) == VAZIO
        assert state.must_eat is False

    def test_eating_switches_player(self) -> None:
        """Após captura, o turno passa para o adversário."""
        state = TrilhaState()
        state.mark(Move(origin=-1, destination=0))   # BRANCO
        state.mark(Move(origin=-1, destination=16))  # PRETO
        state.mark(Move(origin=-1, destination=1))   # BRANCO
        state.mark(Move(origin=-1, destination=17))  # PRETO
        state.mark(Move(origin=-1, destination=2))   # BRANCO → trinca
        state.mark(Move(origin=-1, destination=16))  # BRANCO captura
        assert state.current_player == PRETO

    def test_spoke_mill_detected(self) -> None:
        """Mill em spoke (conexão radial): posições 1-9-17."""
        state = TrilhaState()
        state.mark(Move(origin=-1, destination=1))   # BRANCO
        state.mark(Move(origin=-1, destination=0))   # PRETO
        state.mark(Move(origin=-1, destination=9))   # BRANCO
        state.mark(Move(origin=-1, destination=2))   # PRETO
        state.mark(Move(origin=-1, destination=17))  # BRANCO → trinca 1-9-17
        assert state.must_eat is True


# ---------------------------------------------------------------------------
# Fase de movimento
# ---------------------------------------------------------------------------


class TestMovementPhase:
    def test_movement_moves_use_origin_and_destination(
        self, state_after_placement: TrilhaState
    ) -> None:
        moves = state_after_placement.get_moves()
        # Após colocação completa, movimentos têm origin != -1
        non_placement = [m for m in moves if not m.is_placement()]
        assert len(non_placement) > 0

    def test_movement_only_from_current_player_pieces(
        self, state_after_placement: TrilhaState
    ) -> None:
        state = state_after_placement
        moves = state.get_moves()
        player = state.current_player
        for move in moves:
            if not move.is_placement():
                assert state.get_board(move.origin) == player

    def test_movement_only_to_adjacent_empty(
        self, state_after_placement: TrilhaState
    ) -> None:
        from trilha.constants import ADJACENCY

        state = state_after_placement
        moves = state.get_moves()
        for move in moves:
            if not move.is_placement():
                assert state.get_board(move.destination) == VAZIO
                assert move.destination in ADJACENCY[move.origin]

    def test_moving_piece_clears_origin(
        self, state_after_placement: TrilhaState
    ) -> None:
        state = state_after_placement
        moves = state.get_moves()
        move_piece = next(m for m in moves if not m.is_placement())
        state.mark(move_piece)
        assert state.get_board(move_piece.origin) == VAZIO

    def test_moving_piece_occupies_destination(
        self, state_after_placement: TrilhaState
    ) -> None:
        state = state_after_placement
        player = state.current_player
        moves = state.get_moves()
        move_piece = next(m for m in moves if not m.is_placement())
        state.mark(move_piece)
        assert state.get_board(move_piece.destination) == player


# ---------------------------------------------------------------------------
# Utilidade e condição de vitória
# ---------------------------------------------------------------------------


class TestUtility:
    def test_utility_zero_during_game(self, empty_state: TrilhaState) -> None:
        assert empty_state.utility == 0.0

    def test_preto_wins_when_branco_has_less_than_3_pieces(self) -> None:
        """PRETO vence quando BRANCO fica com menos de 3 peças."""
        state = TrilhaState()
        # Forçar estado final: PRETO com 4 peças, BRANCO com 2
        # Simular posições e contadores diretamente via internal state
        state._pieces_placed[BRANCO] = MAX_PIECES
        state._pieces_placed[PRETO] = MAX_PIECES
        state._board[0] = PRETO   # 4 peças PRETO
        state._board[1] = PRETO
        state._board[2] = PRETO
        state._board[3] = PRETO
        state._board[4] = BRANCO  # 2 peças BRANCO (abaixo do mínimo)
        state._board[5] = BRANCO
        state._current_player = PRETO
        state._analyze_utility()
        assert state.utility == 1.0  # PRETO vence

    def test_branco_wins_when_preto_has_less_than_3_pieces(self) -> None:
        state = TrilhaState()
        state._pieces_placed[BRANCO] = MAX_PIECES
        state._pieces_placed[PRETO] = MAX_PIECES
        state._board[0] = BRANCO  # 4 peças BRANCO
        state._board[1] = BRANCO
        state._board[2] = BRANCO
        state._board[3] = BRANCO
        state._board[4] = PRETO   # 2 peças PRETO (abaixo do mínimo)
        state._board[5] = PRETO
        state._current_player = BRANCO
        state._analyze_utility()
        assert state.utility == -1.0  # BRANCO vence


# ---------------------------------------------------------------------------
# Cópia de estado
# ---------------------------------------------------------------------------


class TestStateCopy:
    def test_copy_is_independent(self, empty_state: TrilhaState) -> None:
        copy = empty_state.copy()
        empty_state.mark(Move(origin=-1, destination=0))
        assert copy.get_board(0) == VAZIO  # cópia não foi modificada

    def test_copy_preserves_board(self, empty_state: TrilhaState) -> None:
        empty_state.mark(Move(origin=-1, destination=5))
        copy = empty_state.copy()
        assert copy.get_board(5) == BRANCO

    def test_copy_preserves_player(self, empty_state: TrilhaState) -> None:
        empty_state.mark(Move(origin=-1, destination=0))
        copy = empty_state.copy()
        assert copy.current_player == empty_state.current_player

    def test_copy_preserves_pieces_placed(self, empty_state: TrilhaState) -> None:
        empty_state.mark(Move(origin=-1, destination=0))
        copy = empty_state.copy()
        assert copy.pieces_placed(BRANCO) == 1


# ---------------------------------------------------------------------------
# Contagem de peças
# ---------------------------------------------------------------------------


class TestPieceCounting:
    def test_count_pieces_empty_board(self, empty_state: TrilhaState) -> None:
        counts = empty_state.count_pieces_on_board()
        assert counts[BRANCO] == 0
        assert counts[PRETO] == 0

    def test_count_pieces_after_placement(self, empty_state: TrilhaState) -> None:
        empty_state.mark(Move(origin=-1, destination=0))
        empty_state.mark(Move(origin=-1, destination=1))
        counts = empty_state.count_pieces_on_board()
        assert counts[BRANCO] == 1
        assert counts[PRETO] == 1


# ---------------------------------------------------------------------------
# Move dataclass
# ---------------------------------------------------------------------------


class TestMove:
    def test_placement_move(self) -> None:
        m = Move(origin=-1, destination=5)
        assert m.is_placement() is True

    def test_movement_move(self) -> None:
        m = Move(origin=3, destination=4)
        assert m.is_placement() is False

    def test_move_equality(self) -> None:
        assert Move(origin=0, destination=1) == Move(origin=0, destination=1)
        assert Move(origin=0, destination=1) != Move(origin=0, destination=2)

    def test_move_hashable(self) -> None:
        m_set = {Move(origin=0, destination=1), Move(origin=0, destination=1)}
        assert len(m_set) == 1
