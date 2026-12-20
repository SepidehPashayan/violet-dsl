<div align="center">

# 🟣 Violet (`violet-lang`)

**A lightweight, zero-dependency Domain-Specific Language (DSL) & tree-walk interpreter for modeling atomic database transactions, savepoints, and state constraints.**

[![Python Version](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero-00C853?style=for-the-badge)](https://docs.python.org/3/library/)
[![License: MIT](https://img.shields.io/badge/License-MIT-7C4DFF?style=for-the-badge)](LICENSE)
[![File Extension](https://img.shields.io/badge/Extension-.vit-9C27B0?style=for-the-badge)](#)

[Overview](#-overview) •
[Key Features](#-key-features) •
[Architecture](#-architecture) •
[Quick Start](#-quick-start) •
[Language Reference](#-language-reference) •
[Testing](#-testing)

</div>

---

## 📖 Overview

**Violet** is an imperative, statically-checkable programming language built from scratch in pure Python. Designed specifically to simulate **ACID-style transactional workflows**, Violet seamlessly blends standard programming constructs (functions, typed variables, conditionals, loops) with first-class database transaction primitives (`BEGIN_TX`, `READ`, `WRITE`, `SAVEPOINT`, `COMMIT_TX`, and `ROLLBACK_TX`).

Whether you are studying compiler construction, experimenting with isolated workspace snapshots, or testing transactional business logic, Violet provides a clean, expressive environment with rich compile-time and runtime diagnostics.

---

## ✨ Key Features

| Feature | Description |
| :--- | :--- |
| 🔄 **Native Transaction Engine** | Isolated memory workspaces cloned on `BEGIN_TX`, supporting atomic commits (`COMMIT_TX`), full aborts (`ROLLBACK_TX`), and partial point-in-time rollbacks (`SAVEPOINT`). |
| 📦 **Zero External Dependencies** | Built 100% with the Python standard library—featuring a custom Lexer, Recursive-Descent Parser, AST Evaluator, and lexically scoped Environment. |
| 🛡️ **Built-in State Constraints** | Enforces domain rules automatically during execution (e.g., preventing negative numeric balances on `WRITE` and disallowing nested transactions). |
| 🏷️ **Static & Inferred Typing** | Supports explicit `NUMBER`, `STRING`, and `BOOLEAN` annotations alongside automatic type inference when reading records from the database. |
| 🔍 **Granular Error Diagnostics** | Line-accurate error reporting categorized into `LexicalError`, `SyntaxError`, `SemanticError`, `RuntimeError`, `TxStateError`, `SavepointNotFoundError`, and `ConstraintViolationError`. |
| 📊 **JSON Persistence & Audit Logs** | Seed initial database state via `--db` and export structured post-execution reports (including transaction histories and savepoints) via `--out`. |

---

## 🏗️ Architecture

Violet follows a classic multi-stage interpreter pipeline:

```text
┌──────────────┐     ┌───────────┐     ┌────────────┐     ┌─────────────────┐     ┌───────────────┐
│ Source (.vit)│ ──▶ │   Lexer   │ ──▶ │   Parser   │ ──▶ │   Interpreter   │ ──▶ │ JSON Report / │
│  & db.json   │     │ (Tokens)  │     │   (AST)    │     │ (TX Workspace)  │     │ Final DB State│
└──────────────┘     └───────────┘     └────────────┘     └─────────────────┘     └───────────────┘
```

### Project Structure

```text
Violet/
├── lexer.py          # Tokenizer with line tracking, operators, and comment support
├── ast_nodes.py      # Dataclass definitions for expressions, statements, and TX nodes
├── parser.py         # Recursive-descent parser enforcing operator precedence
├── interpreter.py    # Tree-walk AST interpreter, lexical scoping, and TX state machine
├── errors.py         # Structured exception hierarchy for compile-time & runtime errors
├── main.py           # CLI entry point, JSON DB loader, and execution report generator
└── test/             # Sample .vit programs covering valid flows & error scenarios
    ├── db.json
    ├── first_valid_transfer.vit
    ├── second_valid_loop.vit
    ├── first_error_lexical.vit
    ├── second_error_syntax.vit
    ├── third_error_semantic.vit
    └── forth_error_runtime.vit
```

---

## 🚀 Quick Start

### Prerequisites
* **Python 3.9** or higher (no `pip install` required).

### Installation
```bash
git clone [https://github.com/your-username/violet-lang.git](https://github.com/your-username/violet-lang.git)
cd violet-lang
```

### Running a Program
```bash
python main.py test/first_valid_transfer.vit --db test/db.json --out report.json
```

#### CLI Options
| Argument / Flag | Required | Description |
| :--- | :---: | :--- |
| `<program.vit>` | ✅ | Path to the Violet source code file. |
| `--db <file.json>` | ❌ | Initial key-value JSON database. Uses built-in sample balances if omitted. |
| `--out <file.json>` | ❌ | Exports the final database snapshot and full transaction audit log to JSON. |

---

## 💻 Example: Bank Transfer with Savepoints

Violet source files use the `.vit` extension. Statements terminate with `;`, blocks are wrapped in `{}`, and single-line comments begin with `//`.

```violet
FUNCTION calculate_bonus(amount: NUMBER) {
    RETURN amount * 0.1;
}

LET transfer_amt: NUMBER = 300;
LET bonus: NUMBER = calculate_bonus(transfer_amt);

BEGIN_TX "bank_transfer";
    READ "ali" INTO ali_balance;
    READ "sara" INTO sara_balance;

    IF (ali_balance >= transfer_amt) {
        WRITE "ali" = ali_balance - transfer_amt;
        WRITE "sara" = sara_balance + transfer_amt + bonus;
        SAVEPOINT "transfer_done";

        // Simulate a failed extra deduction and roll back to the savepoint
        WRITE "ali" = 10;
        ROLLBACK_TX("transfer_done");

        COMMIT_TX;
        PRINT("Transfer and bonus committed.");
    } ELSE {
        ROLLBACK_TX;
        PRINT("Insufficient balance.");
    }
```

### Console Output
```text
Transfer and bonus committed.
Final Database State: {'ali': 700, 'sara': 530.0, 'bank_fee': 50}
Transaction History: [('bank_transfer', 'COMMITTED')]
```

---

## 📚 Language Reference

### 1. General-Purpose Constructs
* **Variables & Types:**
  ```violet
  LET count: NUMBER = 10;
  LET label: STRING = "Violet";
  LET is_valid: BOOLEAN = TRUE;
  SET count = count + 5;
  ```
* **Functions:**
  ```violet
  FUNCTION add(a: NUMBER, b: NUMBER) {
      RETURN a + b;
  }
  ```
* **Control Flow:**
  * Conditional: `IF (condition) { ... } ELSE { ... }`
  * Conditional Loop: `WHILE (condition) { ... }`
  * Fixed Iteration Loop: `REPEAT (count) { ... }`
* **Operators & Built-ins:**
  * Arithmetic: `+`, `-`, `*`, `/`, unary `-`
  * Comparison: `==`, `!=`, `<`, `>`, `<=`, `>=`
  * String Concatenation: `"Total: " + total`
  * Output: `PRINT(expression);`

### 2. Transaction Primitives
| Statement | Description |
| :--- | :--- |
| `BEGIN_TX "tx_name";` | Starts a new isolated transaction workspace cloned from the current database. |
| `READ "key" INTO var;` | Reads a record from the active workspace (or committed DB) into `var`. |
| `WRITE "key" = expr;` | Writes a value to the active workspace (throws `ConstraintViolationError` if numeric value `< 0`). |
| `SAVEPOINT "sp_name";` | Saves a point-in-time snapshot of the current transaction workspace. |
| `ROLLBACK_TX("sp_name");` | Restores the transaction workspace back to the named savepoint. |
| `ROLLBACK_TX;` | Aborts the entire active transaction and discards all uncommitted changes. |
| `COMMIT_TX;` | Atomically commits the transaction workspace to the main database. |

---

## 🧪 Testing

The `test/` directory contains sample programs demonstrating valid execution flows as well as error detection across every phase of the pipeline:

```bash
# ✅ Valid Transaction Workflows
python main.py test/first_valid_transfer.vit --db test/db.json
python main.py test/second_valid_loop.vit --db test/db.json

# ❌ Error Handling Verification
python main.py test/first_error_lexical.vit    # [LexicalError] Unexpected character '@'
python main.py test/second_error_syntax.vit    # [SyntaxError] Missing ';'
python main.py test/third_error_semantic.vit   # [SemanticError] Type mismatch
python main.py test/forth_error_runtime.vit    # [TxStateError] WRITE outside BEGIN_TX
```

---

