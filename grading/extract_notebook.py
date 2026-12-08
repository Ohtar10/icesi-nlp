"""Convert a Jupyter notebook JSON into a compact text representation for LLM prompts.

Strips images/base64/HTML and truncates long outputs so the grading prompt
stays within a token budget. Stdlib only (runs on GitHub runners as-is).
"""

import json

DEFAULT_MAX_OUTPUT_CHARS = 2000
DEFAULT_MAX_TOTAL_CHARS = 60000


def _cell_source(cell):
    src = cell.get("source", [])
    if isinstance(src, list):
        return "".join(src)
    return src or ""


def _output_text(output):
    """Extract only plain-text representations from a cell output."""
    ot = output.get("output_type")
    if ot == "stream":
        text = output.get("text", [])
        return "".join(text) if isinstance(text, list) else (text or "")
    if ot in ("execute_result", "display_data"):
        data = output.get("data", {})
        # deliberately skip image/png, text/html, application/pdf, etc.
        text = data.get("text/plain", [])
        return "".join(text) if isinstance(text, list) else (text or "")
    if ot == "error":
        tb = output.get("traceback", [])
        return "ERROR: " + "\n".join(tb)[:500]
    return ""


def notebook_to_text(nb, max_output_chars=DEFAULT_MAX_OUTPUT_CHARS,
                     max_total_chars=DEFAULT_MAX_TOTAL_CHARS):
    parts = []
    for cell in nb.get("cells", []):
        ctype = cell.get("cell_type")
        src = _cell_source(cell)
        if ctype == "markdown":
            if src.strip():
                parts.append("### Celda markdown\n" + src)
        elif ctype == "code":
            parts.append("### Celda de código\n```python\n" + src + "\n```")
            outputs = cell.get("outputs", [])
            texts = [t for t in (_output_text(o) for o in outputs) if t.strip()]
            if texts:
                parts.append("#### Salidas de la celda\n```\n"
                             + "\n---\n".join(t[:max_output_chars] for t in texts)
                             + "\n```")
            elif cell.get("execution_count") is None:
                parts.append("(celda sin ejecutar)")
    text = "\n\n".join(parts)
    if len(text) > max_total_chars:
        text = text[:max_total_chars] + "\n\n... [contenido truncado por límite de tokens] ..."
    return text


def load_notebook(path_or_json):
    if isinstance(path_or_json, (dict,)):
        return path_or_json
    with open(path_or_json, "r", encoding="utf-8") as fh:
        return json.load(fh)


if __name__ == "__main__":
    import sys
    nb = load_notebook(sys.argv[1])
    max_total = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_MAX_TOTAL_CHARS
    print(notebook_to_text(nb, max_total_chars=max_total))
