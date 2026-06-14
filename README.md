# Trilha — Nine Men's Morris com IA

Implementação em Python do jogo de tabuleiro **Trilha** (Nine Men's Morris), com inteligência artificial baseada no algoritmo **Minimax Alpha-Beta com aprofundamento iterativo e limite de tempo**.

---

## Índice

- [Sobre o jogo](#sobre-o-jogo)
- [Demonstração](#demonstração)
- [Arquitetura do projeto](#arquitetura-do-projeto)
- [Como executar](#como-executar)
- [Configuração](#configuração)
- [Regras detalhadas](#regras-detalhadas)
- [Inteligência Artificial](#inteligência-artificial)
- [Testes](#testes)
- [Decisões técnicas](#decisões-técnicas)

---

## Sobre o jogo

**Trilha** (também conhecido como *Nine Men's Morris*, *Mill* ou *Moinho*) é um dos jogos de tabuleiro mais antigos do mundo, com registros de mais de 3.500 anos. Dois jogadores disputam o controle do tabuleiro com 9 peças cada.

**Objetivo:** reduzir o adversário a menos de 3 peças — tornando-o incapaz de formar uma trinca — ou bloquear todos os seus movimentos.

Neste projeto:
- Você joga com **BRANCO (B)**
- A IA joga com **PRETO (P)**
- O humano sempre começa

---

## Demonstração

### Tabuleiro vazio (início do jogo)

```
==========================================
         BEM-VINDO AO JOGO TRILHA
   Nine Men's Morris com IA Alpha-Beta
   Voce joga com BRANCO (B)
   IA    joga com PRETO  (P)
==========================================

--------NUMERO DAS CASAS--------
1--------------2---------------3
|     9--------10--------11    |
|     |   17---18---19   |     |
8----16---24        20---12----4
|     |   23---22---21   |     |
|     15-------14--------13    |
7--------------6---------------5
--------TABULEIRO ATUAL---------
1-------------2-------------3
|     9-------10------11    |
|     |   17--18--19  |     |
8-----16--24      20--12----4
|     |   23--22--21  |     |
|     15------14------13    |
7-------------6-------------5
```

### Com peças em jogo

```
B-------------2-------------3
|     9-------10------P     |
|     |   17--18--19  |     |
8-----16--24      20--12----4
|     |   23--22--21  |     |
|     15------14------13    |
7-------------6-------------5
```

> Casas vazias exibem seu número (1–24). Casas ocupadas exibem `B` (branco) ou `P` (preto).

---

## Arquitetura do projeto

```
trilha-main/
├── main.py                    # Ponto de entrada
├── pyproject.toml             # Configuração do projeto e dependências
├── .env.example               # Variáveis de ambiente de exemplo
│
├── trilha/                    # Pacote principal
│   ├── constants.py           # Constantes globais, adjacências, mills pré-indexados
│   ├── models/
│   │   └── move.py            # Move — dataclass imutável (origin, destination)
│   ├── game/
│   │   ├── state.py           # TrilhaState — estado completo do jogo
│   │   └── game.py            # TrilhaGame — regras e transições
│   ├── ai/
│   │   ├── heuristic.py       # Heuristic — avaliação de estados por fase
│   │   └── search.py          # IterativeDeepeningAlphaBetaSearch — IA
│   └── cli/
│       └── main.py            # TrilhaCLI — interface de linha de comando
│
└── tests/
    ├── test_state.py          # Testes do estado do jogo
    ├── test_game.py           # Testes das regras do jogo
    ├── test_heuristic.py      # Testes da função heurística
    └── test_search.py         # Testes do algoritmo de busca
```

### Responsabilidades dos módulos

| Módulo | Responsabilidade |
|---|---|
| `constants.py` | Definições imutáveis: `BRANCO`, `PRETO`, `VAZIO`, grafo de adjacências (`frozenset`), 16 trinças pré-indexadas por posição |
| `models/move.py` | `Move(origin, destination)` — dataclass `frozen=True`; `origin=-1` para colocação/captura |
| `game/state.py` | Tabuleiro (lista de 24 strings), jogador atual, peças colocadas, flag de captura, utilidade, geração e aplicação de movimentos |
| `game/game.py` | Interface stateless do jogo: `get_initial_state`, `get_actions`, `get_result`, `is_terminal`, `get_utility` |
| `ai/heuristic.py` | Avaliação heurística em 3 fases (colocação / movimento / endgame) com 4 fatores ponderados |
| `ai/search.py` | Minimax Alpha-Beta com aprofundamento iterativo, timer e métricas de busca |
| `cli/main.py` | Loop do jogo, leitura de entrada validada, exibição do tabuleiro, configuração por variáveis de ambiente |

---

## Como executar

### Pré-requisitos

- Python 3.10+
- Sem dependências externas (biblioteca AIMA reimplementada nativamente)

### Executar o jogo

```bash
# Clone o repositório
git clone <url-do-repo>
cd trilha-main

# Execute
PYTHONPATH=. python3 main.py
```

### Alterar tempo de raciocínio da IA

```bash
# IA pensa por no máximo 5 segundos (padrão: 10)
TRILHA_AI_TIME=5 PYTHONPATH=. python3 main.py
```

### Ativar logs detalhados

```bash
TRILHA_LOG_LEVEL=INFO PYTHONPATH=. python3 main.py
```

---

## Configuração

Copie `.env.example` para `.env` e ajuste conforme necessário (as variáveis são lidas diretamente do ambiente):

| Variável | Padrão | Descrição |
|---|---|---|
| `TRILHA_AI_TIME` | `10` | Tempo máximo de busca da IA em segundos |
| `TRILHA_LOG_LEVEL` | `WARNING` | Nível de log: `DEBUG`, `INFO`, `WARNING`, `ERROR` |

---

## Regras detalhadas

### Tabuleiro

O tabuleiro tem **24 casas** distribuídas em 3 anéis concêntricos conectados por 4 "spokes" (raios).

```
1--------------2---------------3
|     9--------10--------11    |
|     |   17---18---19   |     |
8----16---24        20---12----4
|     |   23---22---21   |     |
|     15-------14--------13    |
7--------------6---------------5
```

### Fases do jogo

| Fase | Condição | Ação permitida |
|---|---|---|
| **Colocação** | Jogador ainda não colocou 9 peças | Coloca peça em qualquer casa vazia |
| **Movimento** | Todas as 9 peças foram colocadas e jogador tem > 3 peças | Move para casa adjacente vazia |
| **Voo** (endgame) | Jogador tem exatamente 3 peças | Move para qualquer casa vazia |

### Trinca (Mill)

Ao alinhar **3 peças em linha** (horizontal ou vertical), o jogador pode **remover** uma peça do adversário. Existem **16 trinças possíveis** no tabuleiro.

### Captura

- Ao remover uma peça, o contador de movimentos sem captura é zerado
- Não é possível remover uma peça que faz parte de uma trinca do adversário *(regra opcional — não implementada; todas as peças são capturáveis)*

### Condições de término

| Situação | Resultado |
|---|---|
| Adversário com menos de 3 peças | Vitória |
| Mais de 6 movimentos consecutivos sem captura | Empate |

### Como inserir sua jogada

**Fase de colocação:**
```
Digite a posicao onde quer adicionar uma peca (1-24):
> 1
```

**Fase de movimento:**
```
Digite sua jogada - posicao atual e posicao de destino (ex: 1 2):
> 1 2
```

**Após formar trinca:**
```
Voce formou uma TRINCA! Escolha a posicao de uma peca adversaria para remover (1-24):
> 10
```

---

## Inteligência Artificial

### Algoritmo

A IA usa **Minimax com poda Alpha-Beta e aprofundamento iterativo** (*Iterative Deepening Alpha-Beta Search*):

1. Começa buscando com profundidade 1
2. Incrementa a profundidade a cada iteração
3. Para ao atingir o **limite de tempo** (`TRILHA_AI_TIME`) ou **profundidade máxima** (7)
4. Retorna o melhor movimento da última iteração completa

### Função heurística

A avaliação de estados não-terminais combina 4 fatores ponderados por fase:

$$h(s) = (w_1 \cdot F_1 + w_3 \cdot F_3 + w_4 \cdot F_4 + w_8 \cdot F_8) \times 0{,}0008$$

| Fator | Descrição | Fase 0 | Fase 1 | Fase 2 |
|---|---|---|---|---|
| **F1** | Trinca fechada pelo adversário no último lance | 18 | 14 | 16 |
| **F3** | Diferença de peças com mobilidade bloqueada | 1 | 10 | 0 |
| **F4** | Diferença no número de peças (PRETO − BRANCO) | 9 | 11 | 0 |
| **F8** | Configuração vencedora geral (combinação de F1+F3+F4) | 0 | 1086 | 1190 |

> Positivo = vantagem PRETO; negativo = vantagem BRANCO

### Convenção de utilidade

| Valor | Significado |
|---|---|
| `+1.0` | PRETO venceu |
| `-1.0` | BRANCO venceu |
| `0.0` | Jogo em andamento |

---

## Testes

```bash
# Instalar pytest (caso necessário)
pip3 install pytest --break-system-packages

# Executar todos os testes
PYTHONPATH=. pytest tests/ -v

# Com cobertura
PYTHONPATH=. pytest tests/ -v --tb=short
```

**Resultado esperado: 75 testes passando**

```
tests/test_state.py      — 35 testes  (estado, movimentos, trincas, cópia)
tests/test_game.py       — 11 testes  (regras, transições, terminal)
tests/test_heuristic.py  — 19 testes  (fatores, fases, avaliação)
tests/test_search.py     —  8 testes  (IA, métricas, smoke test)
```

---

## Decisões técnicas

### Decisões de projeto

Este projeto foi criado em Python.
Destaques:
| Aspecto | Abordagem escolhida |
|---|---|---|
| Estado do tabuleiro | Atributos nomeados e tipados (sem índices mágicos) |
| Dependência externa | Nenhuma — algoritmo Minimax Alpha-Beta implementado do zero |
| Geração de movimentos | Filtra corretamente apenas peças do jogador atual |
| Heurística | `state.last_move` garante avaliação correta em qualquer profundidade |
| Contador de empate | Incrementa para ambos os jogadores; reset na captura |
| Verificação de trinca | `MILLS_BY_POSITION` pré-computado + `all()` idiomático |
| Testes | 75 testes unitários com pytest |
| Configuração | Variáveis de ambiente (`TRILHA_AI_TIME`, `TRILHA_LOG_LEVEL`) |
| Display | Número da posição nas casas vazias, peça nas ocupadas |

### Estrutura do `Move`

```python
@dataclass(frozen=True)
class Move:
    origin: int       # -1 = colocação ou captura; 0-23 = posição no tabuleiro
    destination: int  # posição de destino (0-23)
```

### Trinças pré-indexadas

```python
MILLS_BY_POSITION[i]  # todas as trincas que passam pela posição i — O(k), k ≤ 3
```

Elimina a necessidade de aritmética de índices complexa para verificar trincas.

### Cópia de estado O(n)

```python
def copy(self) -> TrilhaState:
    new._board = self._board.copy()  # lista de 24 elementos
    ...
```
