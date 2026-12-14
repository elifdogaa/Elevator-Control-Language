# Elevator Control Language (P7) — DSL Compiler & Simulator

A Domain-Specific Language (DSL) compiler and interactive building simulator built with Python, implementing a deterministic LL(1) pipeline (`Scanner -> Parser -> Parse Tree -> Tree-Based Execution -> GUI`).

## Prerequisites & Dependencies
* **Python 3.x** (Python 3.8 or higher recommended)
* **Tkinter** (included in the standard Python library on Windows and macOS; on Linux, install via `sudo apt-get install python3-tk` if needed)
* **External Dependencies:** None. No third-party `pip` packages are required.

## Build & Run Instructions
1. Clone or extract the repository and open a terminal in the **project root directory** (`Elevator-Control-Language/`).
2. Launch the interactive GUI simulator:
   ```bash
   python -m execution_ui.app_ui
   ```
   *(Note: Running with the `-m` flag ensures Python resolves package imports across `scanner`, `parser`, `execution_ui`, and `shared` correctly.)*
3. Click the file selection button in the top bar and load any `.txt` source program from the `tests/` directory (`test_1.txt` – `test_12.txt`).

### Running CLI Pipeline Tests (Optional)
To verify the `Scanner -> Parser` integration across all test files in `tests/`:
```bash
python -m tests.test_parser
```

## Repository Structure
* `scanner/` — Regex/FA-based lexical analyzer (`lexer.py`)
* `parser/` — LL(1) recursive descent parser and parse tree visualizer (`parser.py`)
* `execution_ui/` — Tree-based execution engine (`simulator.py`) and Tkinter GUI (`app_ui.py`)
* `shared/` — Shared `Token` and `ParseTreeNode` data structures (`models.py`)
* `tests/` — Valid and invalid sample source programs (`test_1.txt` – `test_12.txt`) and pipeline tests (`test_parser.py`)

## Formal Grammar (BNF)

```bnf
<Program>       ::= <BuildingDecl> <ElevatorDecl> <StmtList> EOF
<BuildingDecl>  ::= KW_BUILDING INT_LIT KW_FLOORS SEMI
<ElevatorDecl>  ::= KW_ELEVATOR KW_CAPACITY INT_LIT KW_MAX_WEIGHT INT_LIT SEMI

<StmtList>      ::= <Stmt> <StmtList> | ε
<Stmt>          ::= <CallStmt>
                  | <MoveStmt>
                  | <DoorStmt>
                  | <BoardStmt>
                  | <ExitStmt>
                  | <IfStmt>
                  | <RepeatStmt>
                  | <WaitStmt>
                  | <EmergencyStmt>

<CallStmt>      ::= KW_CALL KW_FLOOR INT_LIT SEMI
<MoveStmt>      ::= KW_GO KW_TO KW_FLOOR INT_LIT SEMI
<DoorStmt>      ::= KW_OPEN KW_DOOR SEMI | KW_CLOSE KW_DOOR SEMI
<BoardStmt>     ::= KW_BOARD INT_LIT KW_WEIGHT INT_LIT SEMI
<ExitStmt>      ::= KW_EXIT INT_LIT KW_WEIGHT INT_LIT SEMI
<IfStmt>        ::= KW_IF <Condition> LBRACE <StmtList> RBRACE <ElsePart>
<ElsePart>      ::= KW_ELSE LBRACE <StmtList> RBRACE | ε
<RepeatStmt>    ::= KW_REPEAT INT_LIT LBRACE <StmtList> RBRACE
<WaitStmt>      ::= KW_WAIT INT_LIT SEMI
<EmergencyStmt> ::= KW_EMERGENCY KW_STOP SEMI

<Condition>     ::= <Metric> <RelOp> INT_LIT
<Metric>        ::= KW_LOAD | KW_PASSENGERS | KW_FLOOR
<RelOp>         ::= OP_LTE | OP_GTE | OP_LT | OP_GT | OP_EQ | OP_NEQ
```
