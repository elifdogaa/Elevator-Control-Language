#Tuğba-parser kodu buraya yazılacak
from typing import List, Optional
from shared.models import ParseTreeNode, Token  # Dosya adı farklıysa aşağıda not var


COMP_OPS = {"LE", "GE", "LT", "GT", "EQ", "NE"}
STMT_STARTERS = {
    "KW_CALL",
    "KW_GO",
    "KW_OPEN",
    "KW_CLOSE",
    "KW_BOARD",
    "KW_EXIT",
    "KW_IF",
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

    # <BuildingDecl> ::= BUILDING <INT> FLOORS ;
    def parse_building_decl(self) -> ParseTreeNode:
        node = ParseTreeNode("BuildingDecl", line=self.current.line)
        node.add_child(self.match("KW_BUILDING", "BUILDING"))
        node.add_child(self.match("INT", "kat sayısı (tamsayı)"))
        node.add_child(self.match("KW_FLOORS", "FLOORS"))
        node.add_child(self.match("SEMICOLON", ";"))
        return node

    # <ElevatorDecl> ::= ELEVATOR CAPACITY <INT> MAX_WEIGHT <INT> ;
    def parse_elevator_decl(self) -> ParseTreeNode:
        node = ParseTreeNode("ElevatorDecl", line=self.current.line)
        node.add_child(self.match("KW_ELEVATOR", "ELEVATOR"))
        node.add_child(self.match("KW_CAPACITY", "CAPACITY"))
        node.add_child(self.match("INT", "kapasite değeri (tamsayı)"))
        node.add_child(self.match("KW_MAX_WEIGHT", "MAX_WEIGHT"))
        node.add_child(self.match("INT", "maksimum ağırlık (tamsayı)"))
        node.add_child(self.match("SEMICOLON", ";"))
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
        elif t == "KW_IF":
            node.add_child(self.parse_if_stmt())
        else:
            raise ParseError("Geçerli bir komut bekleniyordu.", self.current)
        return node

    # <CallStmt> ::= CALL FLOOR <INT> ;
    def parse_call_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("CallStmt", line=self.current.line)
        node.add_child(self.match("KW_CALL", "CALL"))
        node.add_child(self.match("KW_FLOOR", "FLOOR"))
        node.add_child(self.match("INT", "kat numarası"))
        node.add_child(self.match("SEMICOLON", ";"))
        return node

    # <MoveStmt> ::= GO TO FLOOR <INT> ;
    def parse_move_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("MoveStmt", line=self.current.line)
        node.add_child(self.match("KW_GO", "GO"))
        node.add_child(self.match("KW_TO", "TO"))
        node.add_child(self.match("KW_FLOOR", "FLOOR"))
        node.add_child(self.match("INT", "hedef kat numarası"))
        node.add_child(self.match("SEMICOLON", ";"))
        return node

    # <DoorStmt> ::= OPEN DOOR ; | CLOSE DOOR ;
    def parse_door_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("DoorStmt", line=self.current.line)
        if self.current.type == "KW_OPEN":
            node.add_child(self.match("KW_OPEN", "OPEN"))
        else:
            node.add_child(self.match("KW_CLOSE", "CLOSE"))
        node.add_child(self.match("KW_DOOR", "DOOR"))
        node.add_child(self.match("SEMICOLON", ";"))
        return node

    # <BoardStmt> ::= BOARD <INT> WEIGHT <INT> ;
    def parse_board_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("BoardStmt", line=self.current.line)
        node.add_child(self.match("KW_BOARD", "BOARD"))
        node.add_child(self.match("INT", "binen yolcu sayısı"))
        node.add_child(self.match("KW_WEIGHT", "WEIGHT"))
        node.add_child(self.match("INT", "yolcu ağırlığı"))
        node.add_child(self.match("SEMICOLON", ";"))
        return node

    # <ExitStmt> ::= EXIT <INT> WEIGHT <INT> ;
    def parse_exit_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("ExitStmt", line=self.current.line)
        node.add_child(self.match("KW_EXIT", "EXIT"))
        node.add_child(self.match("INT", "inen yolcu sayısı"))
        node.add_child(self.match("KW_WEIGHT", "WEIGHT"))
        node.add_child(self.match("INT", "inen ağırlık"))
        node.add_child(self.match("SEMICOLON", ";"))
        return node

    # <IfStmt> ::= IF <Condition> { <StmtList> }
    def parse_if_stmt(self) -> ParseTreeNode:
        node = ParseTreeNode("IfStmt", line=self.current.line)
        node.add_child(self.match("KW_IF", "IF"))
        node.add_child(self.parse_condition())
        node.add_child(self.match("LBRACE", "{"))
        node.add_child(self.parse_stmt_list(stop_tokens={"RBRACE"}))
        node.add_child(self.match("RBRACE", "}"))
        return node

    # <Condition> ::= LOAD <CompOp> <INT>
    def parse_condition(self) -> ParseTreeNode:
        node = ParseTreeNode("Condition", line=self.current.line)
        node.add_child(self.match("KW_LOAD", "LOAD"))
        op_tok = self.current
        if op_tok.type not in COMP_OPS:
            raise ParseError("Karşılaştırma operatörü (<=, >=, <, >, ==, !=) bekleniyordu.", op_tok)
        self.pos += 1
        node.add_child(
            ParseTreeNode(
                node_type=op_tok.type,
                value=op_tok.value,
                line=op_tok.line,
            )
        )
        node.add_child(self.match("INT", "karşılaştırma değeri (tamsayı)"))
        return node