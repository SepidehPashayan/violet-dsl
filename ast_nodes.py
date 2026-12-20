from dataclasses import dataclass
from typing import Any, List, Optional, Tuple


@dataclass
class Program:
    declarations: List[Any]


@dataclass
class FunctionDecl:
    name: str
    params: List[Tuple[str, Optional[str]]]
    body: List[Any]
    line: int


@dataclass
class VarDecl:
    name: str
    var_type: Optional[str]
    expr: Any
    line: int


@dataclass
class AssignStmt:
    name: str
    expr: Any
    line: int


@dataclass
class IfStmt:
    condition: Any
    then_branch: List[Any]
    else_branch: Optional[List[Any]]
    line: int


@dataclass
class WhileStmt:
    condition: Any
    body: List[Any]
    line: int


@dataclass
class RepeatStmt:
    count_expr: Any
    body: List[Any]
    line: int


@dataclass
class PrintStmt:
    expr: Any
    line: int


@dataclass
class ReturnStmt:
    expr: Optional[Any]
    line: int


@dataclass
class ExprStmt:
    expr: Any
    line: int


# Violet Domain AST Nodes
@dataclass
class BeginTxStmt:
    tx_name: str
    line: int


@dataclass
class ReadTxStmt:
    key: str
    target_var: str
    line: int


@dataclass
class WriteTxStmt:
    key: str
    expr: Any
    line: int


@dataclass
class SavepointStmt:
    sp_name: str
    line: int


@dataclass
class CommitTxStmt:
    line: int


@dataclass
class RollbackTxStmt:
    sp_name: Optional[str]
    line: int


@dataclass
class BinaryExpr:
    left: Any
    op: str
    right: Any
    line: int


@dataclass
class UnaryExpr:
    op: str
    right: Any
    line: int


@dataclass
class LiteralExpr:
    value: Any
    line: int


@dataclass
class IdentifierExpr:
    name: str
    line: int


@dataclass
class CallExpr:
    callee: str
    args: List[Any]
    line: int