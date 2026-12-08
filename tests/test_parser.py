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


valid_tokens = [
    Token("KW_BUILDING", "BUILDING", 1, 1),
    Token("INT", "8", 1, 10),
    Token("KW_FLOORS", "FLOORS", 1, 12),
    Token("SEMICOLON", ";", 1, 18),
    Token("KW_ELEVATOR", "ELEVATOR", 2, 1),
    Token("KW_CAPACITY", "CAPACITY", 2, 10),
    Token("INT", "6", 2, 19),
    Token("KW_MAX_WEIGHT", "MAX_WEIGHT", 2, 21),
    Token("INT", "500", 2, 32),
    Token("SEMICOLON", ";", 2, 35),
    Token("KW_OPEN", "OPEN", 3, 1),
    Token("KW_DOOR", "DOOR", 3, 6),
    Token("SEMICOLON", ";", 3, 10),
    Token("EOF", "EOF", 3, 11),
]

missing_semicolon_tokens = [
    Token("KW_BUILDING", "BUILDING", 1, 1),
    Token("INT", "8", 1, 10),
    Token("KW_FLOORS", "FLOORS", 1, 12),
    Token("SEMICOLON", ";", 1, 18),
    Token("KW_ELEVATOR", "ELEVATOR", 2, 1),
    Token("KW_CAPACITY", "CAPACITY", 2, 10),
    Token("INT", "6", 2, 19),
    Token("KW_MAX_WEIGHT", "MAX_WEIGHT", 2, 21),
    Token("INT", "500", 2, 32),
    Token("SEMICOLON", ";", 2, 35),
    Token("KW_OPEN", "OPEN", 3, 1),
    Token("KW_DOOR", "DOOR", 3, 6),
    Token("EOF", "EOF", 3, 10),
]

run_test("Geçerli Program", valid_tokens)
run_test("Eksik Noktalı Virgül", missing_semicolon_tokens)