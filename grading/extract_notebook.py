#!/usr/bin/env python3
"""Extract a compact plain-text representation of a Jupyter notebook.

Keeps markdown cells, code cells and textual outputs (stream / execute_result /
error). Drops binary outputs (images, PDFs, large HTML) and truncates long
text so the result is safe to embed in an LLM prompt.

Usage:
    python grading/extract_notebook.py <notebook.ipynb> [out.txt] [--max-cell-output N] [--max-total N]

Prints a JSON stats line to stdout.
"""
import argparse
import json
import sys

SKIP_MIME_PREFIXES = ("image/", "application/pdf", "application/vnd", "text/html")
KEEP_MIME = ("text/plain", "text/", "application/json")


def _truncate(text, limit):
    if text is None:
        return ""
    text = text if isinstance(text, str) else "".join(text)
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... [truncated, {len(text)} chars total]"


def extract(nb_path, max_cell_output=2000, max_total=120000):
    with open(nb_path, encoding="utf-8") as f:
        nb = json.load(f)

    parts = []
    n_cells = 0
    n_code = 0
    n_code_with_output = 0
    n_outputs = 0

    for cell in nb.get("cells", []):
        n_cells += 1
        ctype = cell.get("cell_type")
        src = cell.get("source", "")
        src = src if isinstance(src, str) else "".join(src)
        if ctype == "markdown":
            parts.append(f"### [markdown]\n{src}")
        elif ctype == "code":
            n_code += 1
            block = [f"### [code]\n```python\n{src}\n```"]
            outputs = cell.get("outputs", []) or []
            if outputs:
                n_code_with_output += 1
            for out in outputs:
                n_outputs += 1
                otype = out.get("output_type")
                if otype == "stream":
                    block.append(f"[stdout]\n{_truncate(out.get('text', ''), max_cell_output)}")
                elif otype in ("execute_result", "display_data"):
                    data = out.get("data", {})
                    for mime, payload in data.items():
                        if any(mime.startswith(p) for p in SKIP_MIME_PREFIXES):
                            block.append(f"[{mime} output omitted]")
                            continue
                        block.append(f"[{mime}]\n{_truncate(payload, max_cell_output)}")
                elif otype == "error":
                    block.append(
                        f"[error: {out.get('ename')}] {_truncate(out.get('evalue', ''), max_cell_output)}"
                    )
            parts.append("\n".join(block))

    text = "\n\n---\n\n".join(parts)
    if len(text) > max_total:
        text = text[:max_total] + "\n\n... [notebook truncated at max_total chars]"

    stats = {
        "cells": n_cells,
        "code_cells": n_code,
        "code_cells_with_output": n_code_with_output,
        "outputs": n_outputs,
        "extracted_chars": len(text),
    }
    return text, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("notebook")
    ap.add_argument("out", nargs="?", default="-")
    ap.add_argument("--max-cell-output", type=int, default=2000)
    ap.add_argument("--max-total", type=int, default=120000)
    args = ap.parse_args()

    text, stats = extract(args.notebook, args.max_cell_output, args.max_total)
    if args.out == "-":
        sys.stdout.write(text + "\n")
    else:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print(json.dumps(stats))


if __name__ == "__main__":
    main()
