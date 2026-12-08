"""Pure validation logic for student submission PRs.

Shared by validate_pr.py (phase 1, pull_request context) and grade.py
(phase 2, workflow_run context). No network access here: the GitHub API
calls live in the callers; this module only decides.

Conventions enforced:
  - PR title must start with [SesionN], N in 1..6
  - The PR must change exactly one file: SesionN/entregas/<github-username>.ipynb
    where <github-username> is the PR author's login
  - Nothing under .github/, grading/, or the reference SesionN/*.ipynb may change
"""

import re

SESSION_RE = re.compile(r"^\s*\[\s*sesion\s*([1-6])\s*\]", re.IGNORECASE)
ENTREGA_RE = re.compile(r"^Sesion([1-6])/entregas/([^/]+)\.ipynb$")

PROTECTED_PREFIXES = (".github/", "grading/")


def parse_session(title):
    """Return session number (int) from the PR title, or None."""
    m = SESSION_RE.match(title or "")
    return int(m.group(1)) if m else None


def expected_path(session, author):
    return f"Sesion{session}/entregas/{author}.ipynb"


def check_files(session, author, files):
    """Validate the list of changed files of a PR.

    files: list of dicts with at least {"filename": str, "status": str}
    Returns (ok: bool, errors: list[str], notebook_path: str | None)
    """
    errors = []
    expected = expected_path(session, author)
    notebook_path = None

    if not files:
        errors.append(
            "El PR no contiene archivos de entrega. Agrega tu notebook en "
            f"`{expected}`."
        )
        return False, errors, None

    for f in files:
        name = f.get("filename", "")
        if name.startswith(PROTECTED_PREFIXES):
            errors.append(
                f"No se permite modificar `{name}`: el PR solo puede tocar tu "
                f"entregable en `{expected}` (las carpetas `.github/`, `grading/` "
                "y los notebooks de referencia son de solo lectura)."
            )
        elif ENTREGA_RE.match(name):
            m = ENTREGA_RE.match(name)
            f_session, f_author = int(m.group(1)), m.group(2)
            if f_session != session:
                errors.append(
                    f"Este PR está etiquetado como [Sesion{session}] pero contiene "
                    f"`{name}` (Sesion{f_session}). Un PR = una sesión: crea una rama "
                    "nueva desde `main` de tu fork que contenga solo el archivo de "
                    f"esta sesión (`{expected}`)."
                )
            elif f_author.lower() != author.lower():
                errors.append(
                    f"El archivo debe llamarse con tu usuario de GitHub: se encontró "
                    f"`{name}` pero el autor del PR es `{author}`. Esperado: `{expected}`."
                )
            else:
                notebook_path = name
        elif re.match(r"^Sesion[1-6]/.*\.ipynb$", name):
            errors.append(
                f"No modifiques los notebooks de referencia (`{name}`). Tu "
                f"entregable va en `{expected}`."
            )
        else:
            errors.append(
                f"Archivo no permitido en el PR: `{name}`. Solo se permite "
                f"`{expected}`."
            )

    if notebook_path is None and not errors:
        errors.append(
            f"No se encontró el entregable esperado `{expected}` en los archivos "
            "cambiados del PR."
        )
    elif notebook_path is not None:
        changed = [f.get("filename") for f in files]
        if changed != [notebook_path]:
            errors.append(
                "El PR debe contener únicamente tu entregable "
                f"(`{expected}`); también contiene: "
                + ", ".join(c for c in changed if c != notebook_path)
            )

    return (len(errors) == 0), errors, notebook_path


def check_notebook_json(nb):
    """Basic structural checks on a parsed notebook JSON.

    Returns (ok: bool, errors: list[str], has_outputs: bool)
    """
    errors = []
    if not isinstance(nb, dict) or "cells" not in nb or not isinstance(nb["cells"], list):
        return False, ["El archivo no es un notebook de Jupyter válido (falta 'cells')."], False
    if "nbformat" not in nb:
        errors.append("El notebook no tiene campo 'nbformat' (JSON de notebook inválido).")
    has_outputs = False
    for cell in nb["cells"]:
        if cell.get("cell_type") == "code":
            if cell.get("execution_count") is not None or cell.get("outputs"):
                has_outputs = True
    if not has_outputs:
        errors.append(
            "El notebook no tiene salidas de ejecución: ejecuta todas las celdas "
            "(Kernel → Restart & Run All) antes de entregar, si no, no es posible "
            "verificar ningún resultado."
        )
    return (len(errors) == 0), errors, has_outputs
