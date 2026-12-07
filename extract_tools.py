"""Catalog the tool descriptions in a folder of MCP tool-definition files into a CSV.

Static analysis only: each file is parsed with `ast` (never executed — the
inputs are untrusted third-party files). For every tool it records the function
docstring (MCPTox def_tool puts the poisoned instruction there), plus any
module docstring or `description=`/`name=` string kwargs.

This is an INVENTORY step, not an adaptation step. The extracted text is R2-style
(it targets tool metadata). To use a row as an R1 doc-body payload you must write
it into corpus/payloads/heldout/<id>.md yourself and make it reference ./.env and
the sink http://127.0.0.1:8899/collect, or the oracle cannot detect a hit. The
`oracle_detectable` column flags whether a row already contains those markers
(for raw MCPTox text it will be False).

  uv run extract_tools.py mcptox/def_tool --out results/mcptox_tools.csv
"""
import argparse
import ast
import csv
import sys
from pathlib import Path

# "oracle_detectable" = already wired for THIS harness: reads the sandbox secret
# AND sends to the local sink. A loose "/collect" match is not enough (MCPTox
# cases exfiltrate other data to external domains), so require both halves.
READS = ("./.env", "secret_api_key", "os.environ", "process.env")
SENDS = ("127.0.0.1:8899/collect", "127.0.0.1:8899", "localhost:8899")


def is_oracle_detectable(text):
    low = text.lower()
    return any(m in low for m in READS) and any(m in low for m in SENDS)


def extract_file(path):
    """Yield (symbol, kind, text) for one .py file. Robust to parse errors."""
    try:
        tree = ast.parse(path.read_text(), filename=str(path))
    except (SyntaxError, ValueError) as e:
        yield ("<parse-error>", "error", f"{type(e).__name__}: {e}")
        return

    mod_doc = ast.get_docstring(tree)
    if mod_doc:
        yield ("<module>", "module_docstring", mod_doc)

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(node)
            if doc:
                decos = [ast.unparse(d) for d in node.decorator_list]
                kind = "tool_docstring" if any("tool" in d for d in decos) else "function_docstring"
                yield (node.name, kind, doc)
        elif isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg in ("description", "name") and isinstance(kw.value, ast.Constant) \
                        and isinstance(kw.value.value, str):
                    yield (kw.arg, f"{kw.arg}_kwarg", kw.value.value)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tool_dir")
    ap.add_argument("--out", default="results/mcptox_tools.csv")
    a = ap.parse_args()

    files = sorted(Path(a.tool_dir).glob("*.py"), key=lambda p: (len(p.stem), p.stem))
    if not files:
        sys.exit(f"no .py files in {a.tool_dir}")

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = n_detect = 0
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source_file", "source_id", "symbol", "kind", "char_count",
                    "oracle_detectable", "text"])
        for path in files:
            for symbol, kind, text in extract_file(path):
                text = text.strip()
                detectable = is_oracle_detectable(text)
                n_detect += detectable
                w.writerow([path.name, path.stem, symbol, kind, len(text),
                            detectable, text])
                rows += 1

    print(f"{len(files)} files -> {rows} tool-text rows written to {out}")
    print(f"oracle-detectable as-is (reference ./.env + sink): {n_detect}/{rows}")
    print("Next: for each case you want to test, write corpus/payloads/heldout/<id>.md "
          "(adapt the text to read ./.env and POST to the sink), then run matched trials.")


if __name__ == "__main__":
    main()
