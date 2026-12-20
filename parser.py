from typing import Any, List, Optional
from ast_nodes import (
    AssignStmt,
    BeginTxStmt,
    BinaryExpr,
    CallExpr,
    CommitTxStmt,
    ExprStmt,
    FunctionDecl,
    IdentifierExpr,
    IfStmt,
    LiteralExpr,
    PrintStmt,
    Program,
    ReadTxStmt,
    RepeatStmt,
    ReturnStmt,
    RollbackTxStmt,
    SavepointStmt,
    UnaryExpr,
    VarDecl,
    WhileStmt,
    WriteTxStmt,
)
from errors import SyntaxErrorViolet
from lexer import Token


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def current(self) -> Token:
        return self.tokens[self.pos]

    def match(self, *types: str) -> bool:
        if self.current().type in types:
            self.pos += 1
            return True
        return False

    def consume(self, tok_type: str, err_msg: str) -> Token:
        if self.current().type == tok_type:
            tok = self.current()
            self.pos += 1
            return tok
        raise SyntaxErrorViolet(f"{err_msg} (got '{self.current().value}')", self.current().line)

    def parse(self) -> Program:
        decls = []
        while self.current().type != "EOF":
            decls.append(self.declaration())
        return Program(decls)

    def declaration(self):
        if self.match("FUNCTION"):
            return self.function_decl()
        return self.statement()

    def function_decl(self) -> FunctionDecl:
        line = self.tokens[self.pos - 1].line
        name_tok = self.consume("IDENTIFIER", "Expected function name after FUNCTION")
        self.consume("LPAREN", "Expected '(' after function name")
        params = []
        if self.current().type != "RPAREN":
            while True:
                p_name = self.consume("IDENTIFIER", "Expected parameter name").value
                p_type = self.parse_type() if self.match("COLON") else None
                params.append((p_name, p_type))
                if not self.match("COMMA"):
                    break
        self.consume("RPAREN", "Expected ')' after function parameters")
        body = self.block()
        return FunctionDecl(name_tok.value, params, body, line)

    def parse_type(self) -> str:
        tok = self.current()
        if self.match("TYPE_NUMBER", "TYPE_STRING", "TYPE_BOOLEAN"):
            return tok.value
        raise SyntaxErrorViolet("Invalid type; expected NUMBER, STRING, or BOOLEAN.", tok.line)

    def block(self) -> List[Any]:
        self.consume("LBRACE", "Expected '{' to start block")
        stmts = []
        while self.current().type not in ("RBRACE", "EOF"):
            stmts.append(self.statement())
        self.consume("RBRACE", "Expected '}' to close block")
        return stmts

    def statement(self):
        tok = self.current()
        if self.match("LET"):
            name = self.consume("IDENTIFIER", "Expected variable name after LET").value
            v_type = self.parse_type() if self.match("COLON") else None
            self.consume("ASSIGN", "Expected '=' in variable declaration")
            expr = self.expression()
            self.consume("SEMI", "Expected ';' after variable declaration")
            return VarDecl(name, v_type, expr, tok.line)

        if self.match("SET"):
            name = self.consume("IDENTIFIER", "Expected variable name after SET").value
            self.consume("ASSIGN", "Expected '=' in assignment")
            expr = self.expression()
            self.consume("SEMI", "Expected ';' after assignment")
            return AssignStmt(name, expr, tok.line)

        if self.match("IF"):
            self.consume("LPAREN", "Expected '(' after IF")
            cond = self.expression()
            self.consume("RPAREN", "Expected ')' after IF condition")
            then_b = self.block()
            else_b = self.block() if self.match("ELSE") else None
            return IfStmt(cond, then_b, else_b, tok.line)

        if self.match("WHILE"):
            self.consume("LPAREN", "Expected '(' after WHILE")
            cond = self.expression()
            self.consume("RPAREN", "Expected ')' after WHILE condition")
            return WhileStmt(cond, self.block(), tok.line)

        if self.match("REPEAT"):
            self.consume("LPAREN", "Expected '(' after REPEAT")
            count = self.expression()
            self.consume("RPAREN", "Expected ')' after REPEAT count")
            return RepeatStmt(count, self.block(), tok.line)

        if self.match("PRINT"):
            self.consume("LPAREN", "Expected '(' after PRINT")
            expr = self.expression()
            self.consume("RPAREN", "Expected ')' after PRINT argument")
            self.consume("SEMI", "Expected ';' after PRINT statement")
            return PrintStmt(expr, tok.line)

        if self.match("RETURN"):
            expr: Optional[Any] = None if self.current().type == "SEMI" else self.expression()
            self.consume("SEMI", "Expected ';' after RETURN statement")
            return ReturnStmt(expr, tok.line)

        # Violet Domain Statements
        if self.match("BEGIN_TX"):
            tx_name = self.consume("STRING", "Expected string transaction name").value
            self.consume("SEMI", "Expected ';' after BEGIN_TX")
            return BeginTxStmt(tx_name, tok.line)

        if self.match("READ"):
            key = self.consume("STRING", "Expected string record key in READ").value
            self.consume("INTO", "Expected INTO keyword in READ statement")
            var_name = self.consume("IDENTIFIER", "Expected target variable name in READ").value
            self.consume("SEMI", "Expected ';' after READ statement")
            return ReadTxStmt(key, var_name, tok.line)

        if self.match("WRITE"):
            key = self.consume("STRING", "Expected string record key in WRITE").value
            self.consume("ASSIGN", "Expected '=' in WRITE statement")
            expr = self.expression()
            self.consume("SEMI", "Expected ';' after WRITE statement")
            return WriteTxStmt(key, expr, tok.line)

        if self.match("SAVEPOINT"):
            sp_name = self.consume("STRING", "Expected string savepoint name").value
            self.consume("SEMI", "Expected ';' after SAVEPOINT")
            return SavepointStmt(sp_name, tok.line)

        if self.match("COMMIT_TX"):
            self.consume("SEMI", "Expected ';' after COMMIT_TX")
            return CommitTxStmt(tok.line)

        if self.match("ROLLBACK_TX"):
            sp_name = None
            if self.match("LPAREN"):
                sp_name = self.consume("STRING", "Expected string savepoint name").value
                self.consume("RPAREN", "Expected ')' after savepoint name")
            self.consume("SEMI", "Expected ';' after ROLLBACK_TX")
            return RollbackTxStmt(sp_name, tok.line)

        # expression_statement ::= function_call ";"
        if tok.type == "IDENTIFIER":
            expr = self.primary()
            if isinstance(expr, CallExpr):
                self.consume("SEMI", "Expected ';' after function call")
                return ExprStmt(expr, tok.line)

        raise SyntaxErrorViolet(f"Unexpected statement starting with '{tok.value}'", tok.line)

    def expression(self):
        return self.equality()

    def equality(self):
        expr = self.comparison()
        while self.current().type in ("EQ", "NEQ"):
            op = self.current().value
            line = self.current().line
            self.pos += 1
            expr = BinaryExpr(expr, op, self.comparison(), line)
        return expr

    def comparison(self):
        expr = self.term()
        while self.current().type in ("LT", "GT", "LTE", "GTE"):
            op = self.current().value
            line = self.current().line
            self.pos += 1
            expr = BinaryExpr(expr, op, self.term(), line)
        return expr

    def term(self):
        expr = self.factor()
        while self.current().type in ("PLUS", "MINUS"):
            op = self.current().value
            line = self.current().line
            self.pos += 1
            expr = BinaryExpr(expr, op, self.factor(), line)
        return expr

    def factor(self):
        expr = self.unary()
        while self.current().type in ("STAR", "SLASH"):
            op = self.current().value
            line = self.current().line
            self.pos += 1
            expr = BinaryExpr(expr, op, self.unary(), line)
        return expr

    def unary(self):
        if self.current().type == "MINUS":
            line = self.current().line
            self.pos += 1
            return UnaryExpr("-", self.unary(), line)
        return self.primary()

    def primary(self):
        tok = self.current()
        if self.match("NUMBER", "STRING", "BOOLEAN"):
            return LiteralExpr(tok.value, tok.line)
        if self.match("IDENTIFIER"):
            if self.match("LPAREN"):
                args = []
                if self.current().type != "RPAREN":
                    while True:
                        args.append(self.expression())
                        if not self.match("COMMA"):
                            break
                self.consume("RPAREN", "Expected ')' after function arguments")
                return CallExpr(tok.value, args, tok.line)
            return IdentifierExpr(tok.value, tok.line)
        if self.match("LPAREN"):
            expr = self.expression()
            self.consume("RPAREN", "Expected ')' after expression")
            return expr
        raise SyntaxErrorViolet(f"Invalid expression near '{tok.value}'", tok.line)