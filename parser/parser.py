from typing import List, Optional
from shared.models import ParseTreeNode, Token


COMP_OPS = {"OP_LTE", "OP_GTE", "OP_EQ", "OP_NEQ", "OP_LT", "OP_GT"}
COND_VARS = {"KW_LOAD", "KW_PASSENGERS", "KW_FLOOR"}
STMT_STARTERS = {
    "KW_CALL",
    "KW_GO",
    "KW_OPEN",
    "KW_CLOSE",
    "KW_BOARD",
    "KW_EXIT",
    "KW_WAIT",
    "KW_EMERGENCY",
    "KW_IF",
    "KW_REPEAT",
}


class ParseError(Exception):
    def __init__(self, message: str, token: Optional[Token] = None):
        if token is not None:
            formatted = (
                f"[Syntax Error] Satır {token.line}, Sütun {token.column}: "
                f"{message} (Bulunan: {token.value!r}, Tür: {token.type})"
            )
        else:
            formatted = f"[Syntax Error] {message}"
        super().__init__(formatted)
        self.token = token


def format_parse_tree(node: ParseTreeNode, indent: str = "", is_last: bool = True) -> str:
    connector = "└── " if is_last else "├── "
    label = node.node_type
    if node.value is not None:
        label += f" ({node.value!r})"
    if node.line is not None:
        label += f" [L{node.line}]"

    lines = [f"{indent}{connector}{label}"] if indent else [label]
    child_indent = indent + ("    " if is_last else "│   ")
    for idx, child in enumerate(node.children):
        lines.append(format_parse_tree(child, child_indent, idx == len(node.children) - 1))
    return "\n".join(lines)


class ElevatorParser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    @property
    def current(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return self.tokens[-1]

    def match(self, expected_type: str, description: Optional[str] = None) -> ParseTreeNode:
        tok = self.current
        if tok.type == expected_type:
            self.pos += 1
            return ParseTreeNode(
                node_type=tok.type,
                value=tok.value,
                line=tok.line,
            )
        expected_label = description or expected_type
        raise ParseError(f"'{expected_label}' bekleniyordu.", tok)

    def parse(self) -> ParseTreeNode:
        root = self.parse_program()
        if self.current.type != "EOF":
            raise ParseError("Program sonundan sonra beklenmeyen token bulundu.", self.current)
        return root

    # <Program> ::= <BuildingDecl> <ElevatorDecl> <StmtList>
    def parse_program(self) -> ParseTreeNode:
        node = ParseTreeNode("Program", line=self.current.line)
        node.add_child(self.parse_building_decl())
        node.add_child(self.parse_elevator_decl())
        node.add_child(self.parse_stmt_list(stop_tokens={"EOF"}))
        return node

    # <BuildingDecl> ::= BUILDING <INT_LIT> FLOORS ;
    def parse_building_decl(self) -> ParseTreeNode:
        node = ParseTreeNode("BuildingDecl", line=self.current.line)
        node.add_child(self.match("KW_BUILDING", "BUILDING"))
        node.add_child(self.match("INT_LIT", "kat sayısı (INT_LIT)"))
        node.add_child(self.match("KW_FLOORS", "FLOORS"))
        node.add_child(self.match("SEMI", ";"))
        return node

    # <ElevatorDecl> ::= ELEVATOR CAPACITY <INT_LIT> MAX_WEIGHT <INT_LIT> ;
    def parse_elevator_decl(self) -> ParseTreeNode:
        node = ParseTreeNode("ElevatorDecl", line=self.current.line)
        node.add_child(self.match("KW_ELEVATOR", "ELEVATOR"))
        node.add_child(self.match("KW_CAPACITY", "CAPACITY"))
        node.add_child(self.match("INT_LIT", "kapasite değeri (INT_LIT)"))
        node.add_child(self.match("KW_MAX_WEIGHT", "MAX_WEIGHT"))
        node.add_child(self.match("INT_LIT", "maksimum ağırlık (INT_LIT)"))
        node.add_child(self.match("SEMI", ";"))
        return node

    # <StmtList> ::= <Stmt> <StmtList> | ε
    def parse_stmt_list(self, stop_tokens: set) -> ParseTreeNode:
        node = ParseTreeNode("StmtList", line=self.current.line)
        while self.current.type in STMT_STARTERS:
            node.add_child(self.parse_stmt())
        if self.current.type not in stop_tokens:
            raise ParseError("Geçersiz veya eksik komut/blok sonu.", self.current)
        return node

    def parse_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("Stmt", line=self.current.line)
        t = self.current.type
        if t == "KW_CALL":
            node.add_child(self.parse_call_stmt())
        elif t == "KW_GO":
            node.add_child(self.parse_move_stmt())
        elif t in ("KW_OPEN", "KW_CLOSE"):
            node.add_child(self.parse_door_stmt())
        elif t == "KW_BOARD":
            node.add_child(self.parse_board_stmt())
        elif t == "KW_EXIT":
            node.add_child(self.parse_exit_stmt())
        elif t == "KW_WAIT":
            node.add_child(self.parse_wait_stmt())
        elif t == "KW_EMERGENCY":
            node.add_child(self.parse_emergency_stmt())
        elif t == "KW_IF":
            node.add_child(self.parse_if_stmt())
        elif t == "KW_REPEAT":
            node.add_child(self.parse_repeat_stmt())
        else:
            raise ParseError("Geçerli bir komut bekleniyordu.", self.current)
        return node

    # <CallStmt> ::= CALL FLOOR <INT_LIT> ;
    def parse_call_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("CallStmt", line=self.current.line)
        node.add_child(self.match("KW_CALL", "CALL"))
        node.add_child(self.match("KW_FLOOR", "FLOOR"))
        node.add_child(self.match("INT_LIT", "kat numarası (INT_LIT)"))
        node.add_child(self.match("SEMI", ";"))
        return node

    # <MoveStmt> ::= GO TO FLOOR <INT_LIT> ;
    def parse_move_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("MoveStmt", line=self.current.line)
        node.add_child(self.match("KW_GO", "GO"))
        node.add_child(self.match("KW_TO", "TO"))
        node.add_child(self.match("KW_FLOOR", "FLOOR"))
        node.add_child(self.match("INT_LIT", "hedef kat numarası (INT_LIT)"))
        node.add_child(self.match("SEMI", ";"))
        return node

    # <DoorStmt> ::= (OPEN | CLOSE) DOOR ;
    def parse_door_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("DoorStmt", line=self.current.line)
        if self.current.type == "KW_OPEN":
            node.add_child(self.match("KW_OPEN", "OPEN"))
        else:
            node.add_child(self.match("KW_CLOSE", "CLOSE"))
        node.add_child(self.match("KW_DOOR", "DOOR"))
        node.add_child(self.match("SEMI", ";"))
        return node

    # <BoardStmt> ::= BOARD <INT_LIT> WEIGHT <INT_LIT> ;
    def parse_board_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("BoardStmt", line=self.current.line)
        node.add_child(self.match("KW_BOARD", "BOARD"))
        node.add_child(self.match("INT_LIT", "binen yolcu sayısı (INT_LIT)"))
        node.add_child(self.match("KW_WEIGHT", "WEIGHT"))
        node.add_child(self.match("INT_LIT", "yolcu ağırlığı (INT_LIT)"))
        node.add_child(self.match("SEMI", ";"))
        return node

    # <ExitStmt> ::= EXIT <INT_LIT> WEIGHT <INT_LIT> ;
    def parse_exit_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("ExitStmt", line=self.current.line)
        node.add_child(self.match("KW_EXIT", "EXIT"))
        node.add_child(self.match("INT_LIT", "inen yolcu sayısı (INT_LIT)"))
        node.add_child(self.match("KW_WEIGHT", "WEIGHT"))
        node.add_child(self.match("INT_LIT", "inen ağırlık (INT_LIT)"))
        node.add_child(self.match("SEMI", ";"))
        return node

    # <WaitStmt> ::= WAIT <INT_LIT> ;
    def parse_wait_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("WaitStmt", line=self.current.line)
        node.add_child(self.match("KW_WAIT", "WAIT"))
        node.add_child(self.match("INT_LIT", "bekleme süresi (INT_LIT)"))
        node.add_child(self.match("SEMI", ";"))
        return node

    # <EmergencyStmt> ::= EMERGENCY STOP ;
    def parse_emergency_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("EmergencyStmt", line=self.current.line)
        node.add_child(self.match("KW_EMERGENCY", "EMERGENCY"))
        node.add_child(self.match("KW_STOP", "STOP"))
        node.add_child(self.match("SEMI", ";"))
        return node

    # <IfStmt> ::= IF <Condition> { <StmtList> } (ELSE { <StmtList> })?
    def parse_if_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("IfStmt", line=self.current.line)
        node.add_child(self.match("KW_IF", "IF"))
        node.add_child(self.parse_condition())
        node.add_child(self.match("LBRACE", "{"))
        node.add_child(self.parse_stmt_list(stop_tokens={"RBRACE"}))
        node.add_child(self.match("RBRACE", "}"))
        if self.current.type == "KW_ELSE":
            node.add_child(self.match("KW_ELSE", "ELSE"))
            node.add_child(self.match("LBRACE", "{"))
            node.add_child(self.parse_stmt_list(stop_tokens={"RBRACE"}))
            node.add_child(self.match("RBRACE", "}"))
        return node

    # <RepeatStmt> ::= REPEAT <INT_LIT> { <StmtList> }
    def parse_repeat_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("RepeatStmt", line=self.current.line)
        node.add_child(self.match("KW_REPEAT", "REPEAT"))
        node.add_child(self.match("INT_LIT", "tekrar sayısı (INT_LIT)"))
        node.add_child(self.match("LBRACE", "{"))
        node.add_child(self.parse_stmt_list(stop_tokens={"RBRACE"}))
        node.add_child(self.match("RBRACE", "}"))
        return node

    # <Condition> ::= (LOAD | PASSENGERS | FLOOR) <CompOp> <INT_LIT>
    def parse_condition(self) -> ParseTreeNode:
        node = ParseTreeNode("Condition", line=self.current.line)
        var_tok = self.current
        if var_tok.type not in COND_VARS:
            raise ParseError("Koşul değişkeni (LOAD, PASSENGERS, FLOOR) bekleniyordu.", var_tok)
        self.pos += 1
        node.add_child(
            ParseTreeNode(
                node_type=var_tok.type,
                value=var_tok.value,
                line=var_tok.line,
            )
        )

        op_tok = self.current
        if op_tok.type not in COMP_OPS:
            raise ParseError("Karşılaştırma operatörü (<=, >=, ==, !=, <, >) bekleniyordu.", op_tok)
        self.pos += 1
        node.add_child(
            ParseTreeNode(
                node_type=op_tok.type,
                value=op_tok.value,
                line=op_tok.line,
            )
        )

        node.add_child(self.match("INT_LIT", "karşılaştırma değeri (INT_LIT)"))
        return node