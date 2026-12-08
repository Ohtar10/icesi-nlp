#!/usr/bin/env python3
"""Phase 1 (validate-pr.yml): deterministic validation of a student submission PR.

Runs on `pull_request` from a fork: read-only token, no secrets. Uses the `gh`
CLI (GH_TOKEN env) only to *read* PR metadata. Exits non-zero with a clear,
student-facing message when a rule is violated.

Rules enforced:
  1. PR title must start with "[SesionN]" (N in 1..6)  -> declares the session.
  2. The PR must change EXACTLY ONE file:
        SesionN/entregas/<github-username>.ipynb
     - touching .github/**, grading/** or reference notebooks -> rejected
     - touching entregas/ of another session -> rejected (one session per PR)
  3. The file name must be the PR author's GitHub login.
  4. The submission blob must not be identical to any reference notebook
     in the base branch (exact-copy plagiarism check via git blob sha).
  5. The notebook must be valid nbformat and show execution evidence
     (at least one code cell with outputs).

On success, writes metadata.json + submission.txt into ARTIFACT_DIR (default
"submission") for the phase-2 workflow to pick up.
"""
import json
import os
import re
import subprocess
import sys

TITLE_RE = re.compile(r"^\[Sesion([1-6])\]\s*\S", re.IGNORECASE)
DELIVERY_RE = re.compile(r"^Sesion([1-6])/entregas/([^/]+)\.ipynb$")

FORBIDDEN_PREFIXES = (".github/", "grading/")


def gh_json(*args):
    proc = subprocess.run(
        ["gh", "api", *args, "--paginate"],
        capture_output=True, text=True, env=os.environ,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gh api {' '.join(args)} failed: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def fail(msg):
    print(f"::error::{msg}")
    print(f"\n## ❌ Validación fallida\n\n{msg}\n", file=sys.stderr)
    sys.exit(1)


def write_summary(lines):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


def validate(title, author, files, base_ref, repo, submission_path_local):
    """Pure validation logic. `files` = list of {filename, status, sha}."""
    m = TITLE_RE.match(title or "")
    if not m:
        fail(
            "El título del PR debe empezar con `[SesionN]`, por ejemplo "
            "`[Sesion2] Mi caso de clasificación`. Renombra el PR para reintentar."
        )
    session = int(m.group(1))

    active = [f for f in files if f.get("status") != "removed"]
    if not active:
        fail("El PR no agrega ni modifica ningún archivo.")

    allowed = []
    for f in active:
        name = f["filename"]
        if any(name.startswith(p) for p in FORBIDDEN_PREFIXES):
            fail(
                f"Este PR modifica `{name}`, que es configuración del curso "
                "(`.github/` o `grading/`) y no se puede cambiar desde un fork. "
                "Crea una rama nueva desde `main` que solo contenga tu entregable."
            )
        dm = DELIVERY_RE.match(name)
        if dm:
            if int(dm.group(1)) != session:
                fail(
                    f"Este PR está etiquetado como `[Sesion{session}]` pero también contiene "
                    f"el archivo `{name}` de otra sesión. **Un PR = una sesión**: crea una rama "
                    f"nueva desde `main` de tu fork que contenga únicamente "
                    f"`Sesion{session}/entregas/<tu-usuario>.ipynb`."
                )
            allowed.append((dm, f))
            continue
        if re.match(r"^Sesion[1-6]/", name):
            fail(
                f"Este PR modifica el notebook de referencia `{name}`. Los notebooks de "
                "referencia no se pueden modificar; tu entregable va en "
                f"`Sesion{session}/entregas/<tu-usuario>.ipynb`."
            )
        fail(
            f"El archivo `{name}` no sigue la convención de entregables. Solo se permite "
            f"agregar/modificar UN archivo: `Sesion{session}/entregas/<tu-usuario-de-github>.ipynb`."
        )

    if len(allowed) != 1:
        fail(
            f"Se esperaba exactamente 1 entregable, pero el PR contiene {len(allowed)}. "
            f"Un PR = una sesión = un notebook en `Sesion{session}/entregas/`."
        )

    dm, f = allowed[0]
    username_in_path = dm.group(2)
    if username_in_path.lower() != (author or "").lower():
        fail(
            f"El archivo debe llamarse `<tu-usuario-de-github>.ipynb`. Este PR es de "
            f"`{author}` pero el archivo es `{f['filename']}`. Renombra el archivo a "
            f"`Sesion{session}/entregas/{author}.ipynb`."
        )

    # Exact-copy check against reference notebooks in the base branch (blob sha).
    tree = gh_json(f"repos/{repo}/git/trees/{base_ref}?recursive=1")
    ref_shas = {
        item["sha"]
        for item in tree.get("tree", [])
        if item["type"] == "blob"
        and re.match(r"^Sesion[1-6]/[^/]+\.ipynb$", item["path"])
        and "/entregas/" not in item["path"]
    }
    if f.get("sha") in ref_shas:
        fail(
            "El notebook entregado es idéntico a un notebook de referencia del curso. "
            "Debes elaborar tu propio caso con datos diferentes, no reenviar la referencia."
        )

    # Notebook structural checks (file is present locally: phase 1 checked out the PR head).
    import nbformat

    try:
        nb = nbformat.read(submission_path_local, as_version=4)
    except Exception as e:
        fail(f"El notebook no es un .ipynb válido (JSON corrupto o formato desconocido): {e}")
    try:
        nbformat.validate(nb)
    except Exception:
        # Tolerate strict-schema issues (e.g. legacy notebooks without cell ids);
        # the structural checks below are what actually matter.
        pass
    if not isinstance(nb.get("cells"), list):
        fail("El notebook no tiene una lista de celdas válida.")

    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    with_output = [c for c in code_cells if c.get("outputs")]
    if not code_cells:
        fail("El notebook no tiene celdas de código.")
    if not with_output:
        fail(
            "El notebook no muestra ninguna salida de ejecución (ninguna celda de código "
            "tiene output). Ejecuta todas las celdas (Kernel → Restart & Run All) antes de "
            "enviar, para que la calificación pueda verificar los resultados."
        )

    return {
        "session": session,
        "path": f["filename"],
        "blob_sha": f.get("sha"),
        "author": author,
        "title": title,
        "code_cells": len(code_cells),
        "code_cells_with_output": len(with_output),
    }


def main():
    repo = os.environ["REPO"]
    pr_number = os.environ["PR_NUMBER"]
    title = os.environ.get("PR_TITLE", "")
    author = os.environ.get("PR_AUTHOR", "")
    head_sha = os.environ.get("HEAD_SHA", "")
    base_ref = os.environ.get("BASE_REF", "main")
    artifact_dir = os.environ.get("ARTIFACT_DIR", "submission")

    files = gh_json(
        f"repos/{repo}/pulls/{pr_number}/files",
        "--jq", "[.[] | {filename, status, sha}]",
    )

    # The delivery path is deterministic once the title is parsed; find it in the file list.
    m = TITLE_RE.match(title or "")
    session = int(m.group(1)) if m else None
    local_path = None
    for f in files:
        dm = DELIVERY_RE.match(f["filename"])
        if dm and session and int(dm.group(1)) == session:
            local_path = f["filename"]
    if local_path is None:
        # Let validate() produce the proper error message.
        local_path = "Sesion%d/entregas/%s.ipynb" % (session or 0, author)

    info = validate(title, author, files, base_ref, repo, local_path)

    os.makedirs(artifact_dir, exist_ok=True)
    metadata = {
        "pr_number": int(pr_number),
        "repo": repo,
        "head_sha": head_sha,
        "base_ref": base_ref,
        "session": info["session"],
        "path": info["path"],
        "author": info["author"],
        "title": info["title"],
        "code_cells": info["code_cells"],
        "code_cells_with_output": info["code_cells_with_output"],
    }
    with open(os.path.join(artifact_dir, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    # Text extraction for debugging/artifact purposes. Phase 2 re-fetches the
    # real content from the API and does NOT trust this file.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from extract_notebook import extract

    text, stats = extract(local_path)
    with open(os.path.join(artifact_dir, "submission.txt"), "w", encoding="utf-8") as f:
        f.write(text)

    write_summary([
        "## ✅ Validación exitosa",
        f"- PR: #{metadata['pr_number']} — {metadata['title']}",
        f"- Sesión: **Sesion{metadata['session']}**",
        f"- Entregable: `{metadata['path']}` (autor: `{metadata['author']}`)",
        f"- Celdas de código: {metadata['code_cells']} "
        f"(con salida: {metadata['code_cells_with_output']})",
        f"- Caracteres extraídos para el prompt: {stats['extracted_chars']}",
        "",
        "La calificación con la rúbrica continúa en el workflow `grade-pr` y se publicará "
        "como comentario de este PR.",
    ])
    print(json.dumps({"ok": True, **metadata}))


if __name__ == "__main__":
    main()
