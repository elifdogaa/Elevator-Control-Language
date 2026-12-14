#Ahsen - scanner kodu
import re
from shared.models import Token
from typing import List, Dict, Any

# reserved keywords for our elevator DSL
KEYWORDS: Dict[str, str] = {
    "BUILDING": "KW_BUILDING",
    "FLOORS": "KW_FLOORS",
    "ELEVATOR": "KW_ELEVATOR",
    "CAPACITY": "KW_CAPACITY",
    "MAX_WEIGHT": "KW_MAX_WEIGHT",
    "CALL": "KW_CALL",
    "FLOOR": "KW_FLOOR",
    "GO": "KW_GO",
    "TO": "KW_TO",
    "OPEN": "KW_OPEN",
    "CLOSE": "KW_CLOSE",
    "DOOR": "KW_DOOR",
    "BOARD": "KW_BOARD",
    "WEIGHT": "KW_WEIGHT",
    "EXIT": "KW_EXIT",
    "IF": "KW_IF",
    "ELSE": "KW_ELSE",
    "LOAD": "KW_LOAD",
    "PASSENGERS": "KW_PASSENGERS",
    "REPEAT": "KW_REPEAT",
    "WAIT": "KW_WAIT",
    "EMERGENCY": "KW_EMERGENCY",
    "STOP": "KW_STOP",
}

# order matters: check 2-char ops before single-char ones so <= doesn't split into < and =
TOKEN_SPECS = [
    ("COMMENT",     r"//[^\n]*"),                 
    ("NEWLINE",     r"\n"),                       
    ("SKIP",        r"[ \t\r]+"),                
    ("OP_LTE",      r"<="),                       
    ("OP_GTE",      r">="),
    ("OP_EQ",       r"=="),
    ("OP_NEQ",      r"!="),
    ("OP_LT",       r"<"),                        
    ("OP_GT",       r">"),
    ("INVALID_NUM", r"-?[0-9]+[A-Za-z_]+"),     # catch malformed numbers like 123abc early
    ("INT_LIT",     r"-?[0-9]+"),                
    ("SEMI",        r";"),
    ("LBRACE",      r"\{"),
    ("RBRACE",      r"\}"),
    ("WORD",        r"[A-Za-z_][A-Za-z0-9_]*"),   
    ("MISMATCH",    r"."),                          # fallback for any illegal/unknown char
MASTER_REGEX = re.compile("|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPECS))

class LexicalError(Exception):
    """Sözcüksel analiz sırasında karşılaşılan hataları temsil eder."""
    pass

def tokenize(source_code: str) -> List[Dict[str, Any]]:
    """Scans raw source text and returns a list of tokens with line/column info."""
    tokens: List[Dict[str, Any]] = []
    line = 1
    line_start = 0

    for match in MASTER_REGEX.finditer(source_code):
        kind = match.lastgroup
        lexeme = match.group()
        column = match.start() - line_start + 1

        if kind == "NEWLINE":
            line += 1
            line_start = match.end()
        elif kind in ("SKIP", "COMMENT"):
        # ignore whitespace and single-line comments
            continue
        elif kind == "INVALID_NUM":
            raise LexicalError(
                f"Lexical Error (Satır {line}, Sütun {column}): Geçersiz sayı formatı '{lexeme}'"
            )
        elif kind == "WORD":
          # no user-defined variables in this DSL, so any unknown word is an error
            if lexeme in KEYWORDS:
                tokens.append({
                    "type": KEYWORDS[lexeme],
                    "lexeme": lexeme,
                    "line": line,
                    "column": column
                })
            else:
                raise LexicalError(
                    f"Lexical Error (Satır {line}, Sütun {column}): Tanımsız komut veya kelime '{lexeme}'"
                )
        elif kind == "MISMATCH":
            raise LexicalError(
                f"Lexical Error (Satır {line}, Sütun {column}): Geçersiz karakter '{lexeme}'"
            )
        else:
            value = int(lexeme) if kind == "INT_LIT" else lexeme
            tokens.append({
                "type": kind,
                "lexeme": value,
                "line": line,
                "column": column
            })

# tack on EOF so the parser knows when the stream ends    
  eof_col = len(source_code) - line_start + 1
    tokens.append({
        "type": "EOF",
        "lexeme": "EOF",
        "line": line,
        "column": eof_col
    })

    return tokens

# quick local sanity check
if __name__ == "__main__":
    sample_code = """
    // Ornek test programi
    BUILDING 8 FLOORS;
    ELEVATOR CAPACITY 6 MAX_WEIGHT 500;
    IF LOAD <= 500 {
        GO TO FLOOR 3;
    }
    """
    try:
        result = tokenize(sample_code)
        for tok in result:
            print(tok)
    except LexicalError as err:
        print(err)
