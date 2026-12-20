import copy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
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
from errors import (
    ConstraintViolationError,
    RuntimeErrorViolet,
    SavepointNotFoundError,
    SemanticError,
    TxStateError,
)


@dataclass
class Savepoint:
    name: str
    workspace_snapshot: Dict[str, Any]


@dataclass
class Transaction:
    name: str
    status: str = "ACTIVE"  # ACTIVE | COMMITTED | ABORTED
    workspace: Dict[str, Any] = field(default_factory=dict)
    savepoints: Dict[str, Savepoint] = field(default_factory=dict)


class ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class Environment:
    def __init__(self, parent: Optional["Environment"] = None):
        self.parent = parent
        self.values: Dict[str, Any] = {}
        self.types: Dict[str, Optional[str]] = {}

    def define(self, name: str, value: Any, declared_type: Optional[str], line: int):
        if name in self.values:
            raise SemanticError(f"Variable '{name}' is already declared in this scope.", line)
        self._check_type(name, value, declared_type, line)
        self.values[name] = value
        self.types[name] = declared_type

    def assign(self, name: str, value: Any, line: int):
        if name in self.values:
            self._check_type(name, value, self.types[name], line)
            self.values[name] = value
            return
        if self.parent:
            self.parent.assign(name, value, line)
            return
        raise SemanticError(f"Undefined variable '{name}'.", line)

    def assign_or_define_from_read(self, name: str, value: Any, line: int):
        if self.contains(name):
            self.assign(name, value, line)
            return
        inferred_type = self._infer_type(value)
        self.define(name, value, inferred_type, line)

    def contains(self, name: str) -> bool:
        if name in self.values:
            return True
        return self.parent.contains(name) if self.parent else False

    def get(self, name: str, line: int) -> Any:
        if name in self.values:
            return self.values[name]
        if self.parent:
            return self.parent.get(name, line)
        raise SemanticError(f"Undefined variable '{name}'.", line)

    @staticmethod
    def _infer_type(value: Any) -> Optional[str]:
        if isinstance(value, bool):
            return "BOOLEAN"
        if isinstance(value, (int, float)):
            return "NUMBER"
        if isinstance(value, str):
            return "STRING"
        return None

    @staticmethod
    def _check_type(name: str, value: Any, expected: Optional[str], line: int):
        if expected is None:
            return
        valid = (
            (expected == "NUMBER" and isinstance(value, (int, float)) and not isinstance(value, bool))
            or (expected == "STRING" and isinstance(value, str))
            or (expected == "BOOLEAN" and isinstance(value, bool))
        )
        if not valid:
            raise SemanticError(f"Type mismatch for '{name}': expected {expected}.", line)


class Interpreter:
    def __init__(self, initial_db: Optional[Dict[str, Any]] = None):
        self.global_env = Environment()
        self.functions: Dict[str, FunctionDecl] = {}
        self.database: Dict[str, Any] = copy.deepcopy(initial_db) if initial_db else {}
        self.active_tx: Optional[Transaction] = None
        self.tx_history: List[Transaction] = []

    def run(self, program: Program):
        for decl in program.declarations:
            if isinstance(decl, FunctionDecl):
                self.functions[decl.name] = decl
            else:
                self.execute(decl, self.global_env)

    def execute_block(self, stmts: List[Any], env: Environment):
        for stmt in stmts:
            self.execute(stmt, env)

    def execute(self, stmt: Any, env: Environment):
        if isinstance(stmt, VarDecl):
            val = self.evaluate(stmt.expr, env)
            env.define(stmt.name, val, stmt.var_type, stmt.line)

        elif isinstance(stmt, AssignStmt):
            val = self.evaluate(stmt.expr, env)
            env.assign(stmt.name, val, stmt.line)

        elif isinstance(stmt, IfStmt):
            cond = self.evaluate(stmt.condition, env)
            if not isinstance(cond, bool):
                raise SemanticError("IF condition must evaluate to BOOLEAN.", stmt.line)
            if cond:
                self.execute_block(stmt.then_branch, Environment(env))
            elif stmt.else_branch is not None:
                self.execute_block(stmt.else_branch, Environment(env))

        elif isinstance(stmt, WhileStmt):
            while True:
                cond = self.evaluate(stmt.condition, env)
                if not isinstance(cond, bool):
                    raise SemanticError("WHILE condition must evaluate to BOOLEAN.", stmt.line)
                if not cond:
                    break
                self.execute_block(stmt.body, Environment(env))

        elif isinstance(stmt, RepeatStmt):
            count = self.evaluate(stmt.count_expr, env)
            if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                raise RuntimeErrorViolet("REPEAT count must be a non-negative integer.", stmt.line)
            for _ in range(count):
                self.execute_block(stmt.body, Environment(env))

        elif isinstance(stmt, PrintStmt):
            val = self.evaluate(stmt.expr, env)
            print(val)

        elif isinstance(stmt, ReturnStmt):
            val = self.evaluate(stmt.expr, env) if stmt.expr is not None else None
            raise ReturnSignal(val)

        elif isinstance(stmt, ExprStmt):
            self.evaluate(stmt.expr, env)

        # Violet Domain Statements Execution
        elif isinstance(stmt, BeginTxStmt):
            if self.active_tx is not None:
                raise TxStateError(
                    f"Transaction '{self.active_tx.name}' is already active; nested transactions are not allowed.",
                    stmt.line,
                )
            self.active_tx = Transaction(name=stmt.tx_name, workspace=copy.deepcopy(self.database))

        elif isinstance(stmt, ReadTxStmt):
            store = self.active_tx.workspace if self.active_tx else self.database
            if stmt.key not in store:
                raise RuntimeErrorViolet(f"Record '{stmt.key}' not found in database.", stmt.line)
            env.assign_or_define_from_read(stmt.target_var, copy.deepcopy(store[stmt.key]), stmt.line)

        elif isinstance(stmt, WriteTxStmt):
            if self.active_tx is None:
                raise TxStateError("WRITE is only allowed inside an active transaction.", stmt.line)
            val = self.evaluate(stmt.expr, env)
            if isinstance(val, (int, float)) and not isinstance(val, bool) and val < 0:
                raise ConstraintViolationError(f"Negative value ({val}) is not allowed for key '{stmt.key}'.", stmt.line)
            self.active_tx.workspace[stmt.key] = val

        elif isinstance(stmt, SavepointStmt):
            if self.active_tx is None:
                raise TxStateError("SAVEPOINT is only allowed inside an active transaction.", stmt.line)
            snap = Savepoint(stmt.sp_name, copy.deepcopy(self.active_tx.workspace))
            self.active_tx.savepoints[stmt.sp_name] = snap

        elif isinstance(stmt, CommitTxStmt):
            if self.active_tx is None:
                raise TxStateError("No active transaction to commit.", stmt.line)
            self.database = copy.deepcopy(self.active_tx.workspace)
            self.active_tx.status = "COMMITTED"
            self.tx_history.append(self.active_tx)
            self.active_tx = None

        elif isinstance(stmt, RollbackTxStmt):
            if self.active_tx is None:
                raise TxStateError("No active transaction to rollback.", stmt.line)
            if stmt.sp_name is not None:
                if stmt.sp_name not in self.active_tx.savepoints:
                    raise SavepointNotFoundError(f"Savepoint '{stmt.sp_name}' does not exist.", stmt.line)
                sp = self.active_tx.savepoints[stmt.sp_name]
                self.active_tx.workspace = copy.deepcopy(sp.workspace_snapshot)
            else:
                self.active_tx.status = "ABORTED"
                self.tx_history.append(self.active_tx)
                self.active_tx = None

    def evaluate(self, expr: Any, env: Environment) -> Any:
        if isinstance(expr, LiteralExpr):
            return expr.value
        if isinstance(expr, IdentifierExpr):
            return env.get(expr.name, expr.line)
        if isinstance(expr, UnaryExpr):
            right = self.evaluate(expr.right, env)
            if not isinstance(right, (int, float)) or isinstance(right, bool):
                raise SemanticError("Unary '-' is only valid on NUMBER.", expr.line)
            return -right
        if isinstance(expr, BinaryExpr):
            l = self.evaluate(expr.left, env)
            r = self.evaluate(expr.right, env)
            op = expr.op
            if op == "+":
                if isinstance(l, str) or isinstance(r, str):
                    return str(l) + str(r)
                return l + r
            if op in ("-", "*", "/"):
                if not (isinstance(l, (int, float)) and isinstance(r, (int, float))) or isinstance(l, bool) or isinstance(r, bool):
                    raise SemanticError(f"Operator '{op}' requires numeric operands.", expr.line)
                if op == "/" and r == 0:
                    raise RuntimeErrorViolet("Division by zero.", expr.line)
                return l - r if op == "-" else (l * r if op == "*" else l / r)
            if op == "==":
                return l == r
            if op == "!=":
                return l != r
            if op in ("<", ">", "<=", ">="):
                return (l < r) if op == "<" else (l > r if op == ">" else (l <= r if op == "<=" else l >= r))

        if isinstance(expr, CallExpr):
            if expr.callee not in self.functions:
                raise SemanticError(f"Undefined function '{expr.callee}'.", expr.line)
            fn = self.functions[expr.callee]
            if len(expr.args) != len(fn.params):
                raise SemanticError(f"Incorrect argument count for function '{fn.name}'.", expr.line)
            fn_env = Environment(self.global_env)
            for (p_name, p_type), arg_expr in zip(fn.params, expr.args):
                fn_env.define(p_name, self.evaluate(arg_expr, env), p_type, expr.line)
            try:
                self.execute_block(fn.body, fn_env)
            except ReturnSignal as ret:
                return ret.value
            return None