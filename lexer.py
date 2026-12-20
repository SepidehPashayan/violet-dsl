from dataclasses import dataclass
from typing import Any, List
from errors import LexicalError


@dataclass
class Token:
    type: str
    value: Any
    line: int


KEYWORDS = {
    # Base Grammar Keywords
    "FUNCTION": "FUNCTION",
    "NUMBER": "TYPE_NUMBER",
    "STRING": "TYPE_STRING",
    "BOOLEAN": "TYPE_BOOLEAN",
    "LET": "LET",
    "SET": "SET",
    "IF": "IF",
    "ELSE": "ELSE",
    "WHILE": "WHILE",
    "REPEAT": "REPEAT",
    "PRINT": "PRINT",
    "RETURN": "RETURN",
    "TRUE": "BOOLEAN",
    "FALSE": "BOOLEAN",
    # Violet Domain-Specific Keywords
    "BEGIN_TX": "BEGIN_TX",
    "READ": "READ",
    "INTO": "INTO",
    "WRITE": "WRITE",
    "SAVEPOINT": "SAVEPOINT",
    "COMMIT_TX": "COMMIT_TX",
    "ROLLBACK_TX": "ROLLBACK_TX",
}


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.tokens: List[Token] = []

    def tokenize(self) -> List[Token]:
        while self.pos < len(self.source):
            ch = self.source[self.pos]

            if ch in " \t\r":
                self.pos += 1
            elif ch == "\n":
                self.line += 1
                self.pos += 1
            elif ch == "/" and self.peek() == "/":
                while self.pos < len(self.source) and self.source[self.pos] != "\n":
                    self.pos += 1
            elif ch.isdigit():
                self.tokens.append(self.read_number())
            elif ch == '"':
                self.tokens.append(self.read_string())
            elif ch.isalpha() or ch == "_":
                self.tokens.append(self.read_identifier())
            else:
                self.tokens.append(self.read_symbol())

        self.tokens.append(Token("EOF", None, self.line))
        return self.tokens

    def peek(self) -> str:
        return self.source[self.pos + 1] if self.pos + 1 < len(self.source) else ""

    def read_number(self) -> Token:
        start = self.pos
        has_dot = False
        while self.pos < len(self.source):
            c = self.source[self.pos]
            if c.isdigit():
                self.pos += 1
            elif c == "." and not has_dot:
                has_dot = True
                self.pos += 1
            else:
                break
        raw = self.source[start:self.pos]
        if raw.endswith("."):
            raise LexicalError(f"Malformed float literal: '{raw}'", self.line)
        val = float(raw) if has_dot else int(raw)
        return Token("NUMBER", val, self.line)

    def read_string(self) -> Token:
        start_line = self.line
        self.pos += 1
        chars = []
        while self.pos < len(self.source) and self.source[self.pos] != '"':
            if self.source[self.pos] == "\n":
                self.line += 1
            chars.append(self.source[self.pos])
            self.pos += 1
        if self.pos >= len(self.source):
            raise LexicalError("Unterminated string literal.", start_line)
        self.pos += 1
        return Token("STRING", "".join(chars), start_line)

    def read_identifier(self) -> Token:
        start = self.pos
        while self.pos < len(self.source) and (self.source[self.pos].isalnum() or self.source[self.pos] == "_"):
            self.pos += 1
        text = self.source[start:self.pos]
        tok_type = KEYWORDS.get(text, "IDENTIFIER")
        if tok_type == "BOOLEAN":
            return Token("BOOLEAN", text == "TRUE", self.line)
        return Token(tok_type, text, self.line)

    def read_symbol(self) -> Token:
        ch = self.source[self.pos]
        two = ch + self.peek()
        two_char_ops = {"==": "EQ", "!=": "NEQ", "<=": "LTE", ">=": "GTE"}
        if two in two_char_ops:
            self.pos += 2
            return Token(two_char_ops[two], two, self.line)

        single_char_ops = {
            "(": "LPAREN", ")": "RPAREN",
            "{": "LBRACE", "}": "RBRACE",
            ",": "COMMA", ":": "COLON", ";": "SEMI",
            "=": "ASSIGN", "+": "PLUS", "-": "MINUS",
            "*": "STAR", "/": "SLASH",
            "<": "LT", ">": "GT",
        }
        if ch in single_char_ops:
            self.pos += 1
            return Token(single_char_ops[ch], ch, self.line)

        raise LexicalError(f"Unexpected character: '{ch}'", self.line)