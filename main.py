import json
import sys
from typing import Any, Dict, Optional
from errors import VioletError
from interpreter import Interpreter
from lexer import Lexer
from parser import Parser


def run_violet_code(code: str, initial_db: Dict[str, Any]) -> Interpreter:
    tokens = Lexer(code).tokenize()
    ast = Parser(tokens).parse()
    interpreter = Interpreter(initial_db=initial_db)
    interpreter.run(ast)
    return interpreter


def load_db(db_path: Optional[str]) -> Dict[str, Any]:
    if not db_path:
        return {"ali": 1000, "sara": 200, "bank_fee": 50}
    with open(db_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Database JSON must be an object/dictionary.")
    return data


def save_report(out_path: str, interp: Interpreter) -> None:
    report = {
        "final_database": interp.database,
        "transactions": [
            {
                "name": tx.name,
                "status": tx.status,
                "savepoints": list(tx.savepoints.keys()),
                "workspace": tx.workspace,
            }
            for tx in interp.tx_history
        ],
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)


def parse_args(argv: list[str]) -> tuple[Optional[str], Optional[str], Optional[str]]:
    db_path: Optional[str] = None
    out_path: Optional[str] = None
    vit_path: Optional[str] = None

    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--db":
            if i + 1 >= len(argv):
                raise ValueError("--db requires a JSON file path.")
            db_path = argv[i + 1]
            i += 2
        elif arg == "--out":
            if i + 1 >= len(argv):
                raise ValueError("--out requires a JSON file path.")
            out_path = argv[i + 1]
            i += 2
        else:
            vit_path = arg
            i += 1

    return vit_path, db_path, out_path


def main() -> int:
    try:
        vit_path, db_path, out_path = parse_args(sys.argv[1:])
        if not vit_path:
            print("Usage: python main.py <program.vit> [--db db.json] [--out report.json]", file=sys.stderr)
            return 1
        initial_db = load_db(db_path)
    except (ValueError, json.JSONDecodeError, OSError) as err:
        print(f"Input/JSON error: {err}", file=sys.stderr)
        return 1

    try:
        with open(vit_path, "r", encoding="utf-8") as f:
            source = f.read()
        interp = run_violet_code(source, initial_db)
        print("Final Database State:", interp.database)
        print("Transaction History:", [(tx.name, tx.status) for tx in interp.tx_history])
        if out_path:
            save_report(out_path, interp)
            print(f"Report saved to {out_path}")
        return 0
    except VioletError as err:
        print(f"Execution failed: {err}", file=sys.stderr)
        return 1
    except OSError as err:
        print(f"File error: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())