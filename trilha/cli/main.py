"""
Interface de linha de comando (CLI) do jogo Trilha.

Substitui ``Trilha.java`` com as seguintes melhorias:
- Configuração via variáveis de ambiente.
- Tratamento robusto de entradas inválidas.
- Logging profissional em vez de System.out.println genéricos.
- Separação clara de responsabilidades entre controle e apresentação.
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Optional

from trilha.constants import BRANCO, PRETO, MAX_MOVES_WITHOUT_CAPTURE
from trilha.game.game import TrilhaGame
from trilha.game.state import TrilhaState
from trilha.ai.heuristic import Heuristic, GamePhase
from trilha.ai.search import IterativeDeepeningAlphaBetaSearch
from trilha.models.move import Move

# ---------------------------------------------------------------------------
# Configuração de logging e ambiente
# ---------------------------------------------------------------------------

_LOG_LEVEL: str = os.getenv("TRILHA_LOG_LEVEL", "WARNING").upper()
logging.basicConfig(
    level=getattr(logging, _LOG_LEVEL, logging.WARNING),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger(__name__)

_AI_TIME_LIMIT: int = int(os.getenv("TRILHA_AI_TIME", "10"))


# ---------------------------------------------------------------------------
# Controlador principal
# ---------------------------------------------------------------------------


class TrilhaCLI:
    """
    Controlador do jogo Trilha via interface de linha de comando.

    Gerencia o loop principal do jogo, a leitura de entradas do usuário,
    os turnos da IA e a exibição do estado do tabuleiro.

    Attributes:
        ai_time_limit: Limite de tempo (em segundos) para a IA pensar.
    """

    def __init__(self, ai_time_limit: int = _AI_TIME_LIMIT) -> None:
        """
        Args:
            ai_time_limit: Tempo máximo de busca para a IA (segundos).
        """
        self._heuristic = Heuristic()
        self._game = TrilhaGame()
        self._state = self._game.get_initial_state()
        self._search = IterativeDeepeningAlphaBetaSearch.create_for(
            self._game,
            util_min=0.0,
            util_max=1.0,
            time_limit=ai_time_limit,
        )
        self.ai_time_limit = ai_time_limit

    def run(self) -> None:
        """
        Inicia e executa o loop principal do jogo até o fim da partida.

        O humano joga com BRANCO (B) e a IA com PRETO (P).
        O humano sempre começa.
        """
        self._print_header()

        while True:
            self._display_board()
            user_move = self._get_user_move()

            if user_move is None:
                print("\nEntrada inválida ou saída solicitada.")
                continue

            game_over = self._play_turn(user_move)
            if game_over:
                self._display_board()
                break

    # ------------------------------------------------------------------
    # Lógica de turno
    # ------------------------------------------------------------------

    def _play_turn(self, user_move: Move) -> bool:
        """
        Executa o turno completo: movimento do humano + resposta da IA.

        Args:
            user_move: Movimento escolhido pelo usuário.

        Returns:
            True se o jogo terminou.
        """
        valid_moves = self._state.get_moves()
        if user_move not in valid_moves:
            print("\nJogada invalida!!! Tente novamente.\n")
            return False

        # Turno do humano (BRANCO)
        self._state.mark(user_move)

        if self._game.is_terminal(self._state):
            print("\n*** BRANCO GANHOU! ***")
            return True

        # Turno(s) da IA (PRETO) — pode incluir captura encadeada
        while self._state.current_player == PRETO:
            print("\n[IA pensando...]")
            ai_move = self._search.make_decision(self._state)

            if ai_move is None:
                print("\nIA sem movimentos. BRANCO GANHOU!")
                return True

            logger.info("IA escolheu: %s", ai_move)
            self._state.mark(ai_move)

        if self._game.is_terminal(self._state):
            print("\n*** PRETO GANHOU! ***")
            return True

        # Verificação de empate
        if self._state.must_eat:
            # Trinca foi formada — captura pendente resets o contador
            self._state.move_count = 0
        elif self._state.move_count > MAX_MOVES_WITHOUT_CAPTURE:
            print("\n*** EMPATE! (muitos movimentos sem captura) ***")
            return True

        return False

    # ------------------------------------------------------------------
    # Leitura de entrada do usuário
    # ------------------------------------------------------------------

    def _get_user_move(self) -> Optional[Move]:
        """
        Lê e valida o movimento do usuário de acordo com a fase atual.

        Returns:
            :class:`~trilha.models.move.Move` válido lido, ou None em caso de erro.
        """
        if self._state.must_eat:
            print(
                "\nVoce formou uma TRINCA! "
                "Escolha a posicao de uma peca adversaria para remover (1-24):"
            )
            pos = self._read_single_int()
            if pos is None:
                return None
            return Move(origin=-1, destination=pos - 1)

        moves = self._state.get_moves()
        if not moves:
            return None

        if moves[0].is_placement():
            print("\nDigite a posicao onde quer adicionar uma peca (1-24):")
            self._heuristic.set_phase(GamePhase.PLACEMENT)
            pos = self._read_single_int()
            if pos is None:
                return None
            return Move(origin=-1, destination=pos - 1)

        print("\nDigite sua jogada - posicao atual e posicao de destino (ex: 1 2):")
        self._heuristic.set_phase(GamePhase.MOVEMENT)
        pair = self._read_two_ints()
        if pair is None:
            return None
        orig, dest = pair
        return Move(origin=orig - 1, destination=dest - 1)

    # ------------------------------------------------------------------
    # Leitura segura de inteiros
    # ------------------------------------------------------------------

    @staticmethod
    def _read_single_int() -> Optional[int]:
        """
        Lê um inteiro no intervalo [1, 24] do stdin.

        Returns:
            Inteiro lido ou None se a entrada for inválida.
        """
        try:
            raw = input("> ").strip()
            value = int(raw)
            if 1 <= value <= 24:
                return value
            print(f"Valor fora do intervalo (1-24): {value}")
            return None
        except (ValueError, EOFError):
            print("Entrada invalida. Digite um numero inteiro.")
            return None

    @staticmethod
    def _read_two_ints() -> Optional[tuple[int, int]]:
        """
        Lê dois inteiros no intervalo [1, 24] separados por espaço.

        Returns:
            Tupla (origem, destino) ou None se a entrada for inválida.
        """
        try:
            parts = input("> ").strip().split()
            if len(parts) != 2:
                print("Informe exatamente dois numeros separados por espaco.")
                return None
            a, b = int(parts[0]), int(parts[1])
            if not (1 <= a <= 24 and 1 <= b <= 24):
                print("Valores fora do intervalo (1-24).")
                return None
            return a, b
        except (ValueError, EOFError):
            print("Entrada invalida. Digite dois numeros inteiros.")
            return None

    # ------------------------------------------------------------------
    # Exibição
    # ------------------------------------------------------------------

    def _display_board(self) -> None:
        """Exibe o template de numeração, o tabuleiro atual e os contadores."""
        counts = self._state.count_pieces_on_board()
        placed_b = self._state.pieces_placed(BRANCO)
        placed_p = self._state.pieces_placed(PRETO)

        print()
        print(TrilhaState.print_template())
        print("--------TABULEIRO ATUAL---------")
        print(self._state)
        print(
            f"Pecas no tabuleiro  — Branco: {counts[BRANCO]}  |  Preto: {counts[PRETO]}"
        )
        print(
            f"Pecas ja colocadas  — Branco: {placed_b}/9  |  Preto: {placed_p}/9"
        )
        print(
            f"Movimentos sem captura: {self._state.move_count}/{MAX_MOVES_WITHOUT_CAPTURE}"
        )

    @staticmethod
    def _print_header() -> None:
        """Exibe o cabeçalho inicial do jogo."""
        print("=" * 42)
        print("         BEM-VINDO AO JOGO TRILHA")
        print("   Nine Men's Morris com IA Alpha-Beta")
        print("   Voce joga com BRANCO (B)")
        print("   IA    joga com PRETO  (P)")
        print("=" * 42)


# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------


def main() -> None:
    """Ponto de entrada principal — instancia e executa o jogo."""
    cli = TrilhaCLI()
    cli.run()


if __name__ == "__main__":
    main()
