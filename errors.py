class VioletError(Exception):
    def __init__(self, category: str, message: str, line: int = 0):
        self.category = category
        self.line = line
        loc = f" (line {line})" if line else ""
        super().__init__(f"[{category}]{loc}: {message}")


class LexicalError(VioletError):
    def __init__(self, message: str, line: int):
        super().__init__("LexicalError", message, line)


class SyntaxErrorViolet(VioletError):
    def __init__(self, message: str, line: int):
        super().__init__("SyntaxError", message, line)


class SemanticError(VioletError):
    def __init__(self, message: str, line: int = 0):
        super().__init__("SemanticError", message, line)


class RuntimeErrorViolet(VioletError):
    def __init__(self, message: str, line: int = 0):
        super().__init__("RuntimeError", message, line)


# Database Transaction Domain Errors
class TxStateError(VioletError):
    def __init__(self, message: str, line: int = 0):
        super().__init__("TxStateError", message, line)


class SavepointNotFoundError(VioletError):
    def __init__(self, message: str, line: int = 0):
        super().__init__("SavepointNotFoundError", message, line)


class ConstraintViolationError(VioletError):
    def __init__(self, message: str, line: int = 0):
        super().__init__("ConstraintViolationError", message, line)