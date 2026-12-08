from parser.parser import ElevatorParser, ParseError, format_parse_tree
from shared.models import Token


def run_test(name: str, tokens: list[Token]) -> None:
    print(f"=== TEST: {name} ===")
    try:
        tree = ElevatorParser(tokens).parse()
        print("Parse başarılı! Parse Tree:")
        print(format_parse_tree(tree))
    except ParseError as err:
        print(f"Parse başarısız! Yürütme engellendi -> {err}")
    print()


# 1) Geçerli program (IF...ELSE, WAIT, EMERGENCY STOP ve REPEAT dahil)
valid_tokens = [
    Token("KW_BUILDING", "BUILDING", 1, 1),
    Token("INT_LIT", "15", 1, 10),
    Token("KW_FLOORS", "FLOORS", 1, 13),
    Token("SEMI", ";", 1, 19),
    Token("KW_ELEVATOR", "ELEVATOR", 2, 1),
    Token("KW_CAPACITY", "CAPACITY", 2, 10),
    Token("INT_LIT", "8", 2, 19),
    Token("KW_MAX_WEIGHT", "MAX_WEIGHT", 2, 21),
    Token("INT_LIT", "640", 2, 32),
    Token("SEMI", ";", 2, 35),
    Token("KW_OPEN", "OPEN", 3, 1),
    Token("KW_DOOR", "DOOR", 3, 6),
    Token("SEMI", ";", 3, 10),
    Token("KW_BOARD", "BOARD", 4, 1),
    Token("INT_LIT", "4", 4, 7),
    Token("KW_WEIGHT", "WEIGHT", 4, 9),
    Token("INT_LIT", "310", 4, 16),
    Token("SEMI", ";", 4, 19),
    Token("KW_CLOSE", "CLOSE", 5, 1),
    Token("KW_DOOR", "DOOR", 5, 7),
    Token("SEMI", ";", 5, 11),
    Token("KW_CALL", "CALL", 6, 1),
    Token("KW_FLOOR", "FLOOR", 6, 6),
    Token("INT_LIT", "6", 6, 12),
    Token("SEMI", ";", 6, 13),
    Token("KW_IF", "IF", 7, 1),
    Token("KW_PASSENGERS", "PASSENGERS", 7, 4),
    Token("OP_GT", ">", 7, 15),
    Token("INT_LIT", "0", 7, 17),
    Token("LBRACE", "{", 7, 19),
    Token("KW_GO", "GO", 8, 5),
    Token("KW_TO", "TO", 8, 8),
    Token("KW_FLOOR", "FLOOR", 8, 11),
    Token("INT_LIT", "6", 8, 17),
    Token("SEMI", ";", 8, 18),
    Token("RBRACE", "}", 9, 1),
    Token("KW_ELSE", "ELSE", 9, 3),
    Token("LBRACE", "{", 9, 8),
    Token("KW_WAIT", "WAIT", 10, 5),
    Token("INT_LIT", "3", 10, 10),
    Token("SEMI", ";", 10, 11),
    Token("RBRACE", "}", 11, 1),
    Token("KW_REPEAT", "REPEAT", 12, 1),
    Token("INT_LIT", "2", 12, 8),
    Token("LBRACE", "{", 12, 10),
    Token("KW_EMERGENCY", "EMERGENCY", 13, 5),
    Token("KW_STOP", "STOP", 13, 15),
    Token("SEMI", ";", 13, 19),
    Token("RBRACE", "}", 14, 1),
    Token("EOF", "EOF", 14, 2),
]

# 2) Hatalı program: OPEN DOOR sonrasında ';' (SEMI) eksik
missing_semicolon_tokens = [
    Token("KW_BUILDING", "BUILDING", 1, 1),
    Token("INT_LIT", "8", 1, 10),
    Token("KW_FLOORS", "FLOORS", 1, 12),
    Token("SEMI", ";", 1, 18),
    Token("KW_ELEVATOR", "ELEVATOR", 2, 1),
    Token("KW_CAPACITY", "CAPACITY", 2, 10),
    Token("INT_LIT", "6", 2, 19),
    Token("KW_MAX_WEIGHT", "MAX_WEIGHT", 2, 21),
    Token("INT_LIT", "500", 2, 32),
    Token("SEMI", ";", 2, 35),
    Token("KW_OPEN", "OPEN", 3, 1),
    Token("KW_DOOR", "DOOR", 3, 6),
    Token("EOF", "EOF", 3, 10),
]

run_test("Geçerli Program", valid_tokens)
run_test("Eksik Noktalı Virgül", missing_semicolon_tokens)