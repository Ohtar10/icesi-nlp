"""Phase 1 (validate-submission workflow, pull_request event).

Validates PR conventions against the GitHub API and the checked-out PR head:
  - title [SesionN]
  - single changed file SesionN/entregas/<author>.ipynb
  - notebook is valid JSON and has execution outputs

Exits non-zero with clear Spanish messages when conventions are violated, so
the student sees a red check with instructions. Phase 2 (grade.py) re-runs the
same checks independently and never trusts this run's results.

Env vars: GITHUB_TOKEN, REPO (owner/repo), PR_NUMBER, GITHUB_OUTPUT (optional)
"""

import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pr_checks import parse_session, check_files, check_notebook_json, expected_path

API = "https://api.github.com"


def api_get(path, token):
    req = urllib.request.Request(
        f"{API}{path}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "icesi-nlp-autograding",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_pr_files(repo, pr_number, token):
    files = []
    page = 1
    while True:
        batch = api_get(f"/repos/{repo}/pulls/{pr_number}/files?per_page=100&page={page}", token)
        if not batch:
            break
        files.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return files


def main():
    token = os.environ["GITHUB_TOKEN"]
    repo = os.environ["REPO"]
    pr_number = int(os.environ["PR_NUMBER"])

    pr = api_get(f"/repos/{repo}/pulls/{pr_number}", token)
    title = pr.get("title", "")
    author = pr.get("user", {}).get("login", "")

    errors = []

    session = parse_session(title)
    if session is None:
        errors.append(
            "El título del PR debe empezar con `[SesionN]` (N = 1..6), por ejemplo: "
            "`[Sesion2] Clasificación de reseñas con BERT`. Renombra el PR para continuar."
        )

    files = list_pr_files(repo, pr_number, token)

    if session is not None:
        ok, file_errors, notebook_path = check_files(session, author, files)
        errors.extend(file_errors)
    else:
        notebook_path = None

    has_outputs = False
    if notebook_path is not None and os.path.exists(notebook_path):
        try:
            with open(notebook_path, "r", encoding="utf-8") as fh:
                nb = json.load(fh)
            ok, nb_errors, has_outputs = check_notebook_json(nb)
            errors.extend(nb_errors)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"No se pudo leer el notebook `{notebook_path}`: {exc}")
    elif notebook_path is not None:
        errors.append(
            f"No se encontró `{notebook_path}` en el checkout del PR (¿el archivo se "
            "agregó en la rama correcta?)."
        )

    if session is not None and notebook_path is not None:
        gh_output = os.environ.get("GITHUB_OUTPUT")
        if gh_output:
            with open(gh_output, "a", encoding="utf-8") as fh:
                fh.write(f"session={session}\n")
                fh.write(f"notebook_path={notebook_path}\n")
                fh.write(f"has_outputs={'true' if has_outputs else 'false'}\n")

    print(f"PR #{pr_number} — título: {title!r} — autor: {author!r}")
    print(f"Archivos cambiados: {[f['filename'] for f in files]}")
    if errors:
        print("\n❌ El PR no cumple las convenciones de entrega:")
        for e in errors:
            print(f"  - {e}")
        print("\nConsulta Sesion*/entregas/README.md y la sección 'Entregables' del README.md del repo.")
        sys.exit(1)

    print(f"\n✅ PR válido: Sesion{session}, entregable `{notebook_path}`, salidas de ejecución presentes: {has_outputs}")


if __name__ == "__main__":
    main()
