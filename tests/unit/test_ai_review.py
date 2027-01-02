"""Pruebas del asistente de PR sin credenciales reales, red ni procesos externos."""

import importlib.util
import json
import runpy
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / ".github" / "scripts" / "ai_review.py"
REPO = "equipo/benchmark"
BOT = 41898282
URL = f"https://github.com/{REPO}/actions/runs/42"


@pytest.fixture
def ai(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("ai_review", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setenv("GITHUB_REPOSITORY", REPO)
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(tmp_path / "event.json"))
    monkeypatch.setenv("GEMINI_API_KEY", "clave-ficticia")
    monkeypatch.setenv("GH_TOKEN", "token-ficticio")
    # Block external requests even when tests run with real credentials in CI.
    opener = Mock()
    opener.open.side_effect = None
    module.http = opener.open
    monkeypatch.setattr(module.urllib.request, "build_opener", Mock(return_value=opener))
    return module


def reply(value):
    return BytesIO(json.dumps(value).encode())


@pytest.fixture
def run():
    return {
        "id": 42,
        "event": "pull_request",
        "head_repository": {"id": 12},
        "head_sha": "abc",
        "pull_requests": [{"number": 7}],
        "conclusion": "success",
    }


@pytest.fixture
def pr():
    return {
        "head": {"sha": "abc", "repo": {"id": 12}},
        "state": "open",
        "user": {"id": 5},
        "title": "Nueva API",
        "body": None,
    }


def write_event(tmp_path, run):
    data = {"workflow_run": run, "repository": {"id": 12}}
    (tmp_path / "event.json").write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def gh(ai, monkeypatch):
    client = Mock()
    monkeypatch.setattr(ai, "github", client)
    return client


@pytest.mark.parametrize(
    "value", ["ghp_abc", "github_pat_abc", "AIzaXYZ", "Bearer abc", "PASSWORD=abc"]
)
def test_oculta_credenciales(ai, value):
    assert ai.sanitize(f"fallo {value} fin") == "fallo [REDACTADO] fin"


def test_sin_clave_no_hay_peticion(ai, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        ai.ask_gemini({})
    ai.http.assert_not_called()


@pytest.mark.parametrize(
    "response", [{}, {"candidates": [{"content": {"parts": [{"text": " "}]}}]}]
)
def test_gemini_sin_respuesta(ai, response):
    ai.http.return_value = reply(response)
    with pytest.raises(RuntimeError, match="Gemini"):
        ai.ask_gemini({})


def test_peticion_y_respuesta_gemini(ai):
    parts = [{"thought": True, "text": "interno"}, {"text": "Primero"}, {"text": "Después"}]
    http = ai.http
    http.return_value = reply({"candidates": [{"content": {"parts": parts}}]})
    context = {"titulo": "Añadir pruebas"}
    assert ai.ask_gemini(context) == "Primero\nDespués"
    request = http.call_args.args[0]
    assert request.get_method() == "POST"
    assert request.get_header("X-goog-api-key") == "clave-ficticia"
    assert "clave-ficticia" not in request.full_url
    assert json.loads(json.loads(request.data)["contents"][0]["parts"][0]["text"]) == context


@pytest.mark.parametrize("value", [True, -1, 0, "7", None])
def test_rechaza_identificadores_invalidos(ai, value):
    with pytest.raises(ValueError, match="Identificador"):
        ai.positive(value)


def test_repo_invalido(ai, monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", "equipo/repo/extra")
    with pytest.raises(ValueError, match="Repositorio"):
        ai.github("pulls/7")
    ai.http.assert_not_called()


def test_no_reenvia_token_al_descargar_log(ai):
    ai.http.return_value = BytesIO(b"Error")
    assert ai.github("actions/jobs/12/logs") == "Error"
    req = ai.http.call_args.args[0]
    assert req.get_header("Authorization") == "Bearer token-ficticio"
    redirect = ai.SafeRedirect()
    target = redirect.redirect_request(req, None, 302, "", {}, "https://logs.example.org/log")
    assert target.get_header("Authorization") is None
    with pytest.raises(RuntimeError, match="Redirección"):
        redirect.redirect_request(req, None, 302, "", {}, "http://logs.example.org/log")
    with pytest.raises(RuntimeError, match="Redirección"):
        redirect.redirect_request(ai.urllib.request.Request(ai.API_URL), None, 302, "", {}, URL)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("pull_requests", []),
        ("pull_requests", [{}, {}]),
        ("event", "push"),
        ("conclusion", "cancelled"),
        ("head_repository", {"id": 99}),
        ("head_repository", None),
    ],
)
def test_evento_no_admitido(ai, run, tmp_path, field, value):
    run[field] = value
    write_event(tmp_path, run)
    ai.main()
    ai.http.assert_not_called()


@pytest.mark.parametrize(
    "change",
    [
        {"user": {"id": 49699333}},
        {"head": {"repo": {"id": 44}, "sha": "abc"}},
        {"state": "closed"},
        {"head": {"repo": None, "sha": "abc"}},
        {"head": {"sha": "nuevo"}},
    ],
)
def test_no_consulta_gemini_para_pr_no_admitida(ai, gh, pr, run, tmp_path, change):
    write_event(tmp_path, run)
    gh.return_value = pr | change
    ai.main()
    gh.assert_called_once_with("pulls/7")
    ai.http.assert_not_called()


def test_limites_y_redaccion_en_fallo(ai, gh, pr, run):
    run["conclusion"] = "failure"
    pr.update(title="ghp_abc", body="a" * 2100)
    steps = [{"name": "Ruff", "conclusion": "success"}, {"name": "Pytest", "conclusion": "failure"}]
    jobs = {"jobs": [{"name": "CI", "conclusion": "failure", "steps": steps, "id": 18}]}
    files = [{"filename": ".env", "patch": "privado"}, {"filename": "app.py", "patch": "z" * 18000}]
    gh.side_effect = [
        jobs,
        files + [{"filename": "bin"}] * 49,
        "otra línea\n" + ("Error " + "x" * 300 + "\n") * 40 + "AssertionError token=abc",
    ]
    data = ai.get_context(pr, 7, run)
    assert data["jobs"][0]["pasos_fallidos"] == ["Pytest"]
    assert data["cambios_truncados"]
    assert len(data["archivos"]) == 50
    assert len(data["descripcion"]) == 2000
    assert len(data["errores"]) == 6000
    assert len(data["cambios"]) == 16000
    assert data["errores"].endswith("AssertionError [REDACTADO]")
    assert "ghp_abc" not in json.dumps(data)
    assert "privado" not in data["cambios"]
    gh.assert_called_with("actions/jobs/18/logs")


def test_log_no_disponible(ai, gh):
    gh.side_effect = HTTPError(URL, 403, "", {}, None)
    assert "no disponible" in ai.diagnostics(10)


def test_actualiza_solo_comentario_propio_en_segunda_pagina(ai, gh, run):
    run["conclusion"] = "failure"
    human = {"id": 1, "user": {"id": 5}, "body": ai.COMMENT_MARKER}
    other = {"id": 2, "user": {"id": BOT}, "body": "Otro workflow"}
    previous = {"id": 3, "user": {"id": BOT}, "body": ai.COMMENT_MARKER + " anterior"}
    gh.side_effect = [[human, other] * 50, [previous], {}]
    ai.publish_comment(7, run, "@ana https://example.org ghp_abc\n![externo](//ejemplo)")
    assert gh.call_count == 3
    assert gh.call_args_list[1].args[0].endswith("page=2")
    path, method, data = gh.call_args.args
    assert (path, method) == ("issues/comments/3", "PATCH")
    assert "CI fallida" in data["body"]
    assert all(value not in data["body"] for value in ("@ana", "example.org", "ghp_abc"))
    assert "\n    ![externo]" in data["body"]


@pytest.mark.parametrize("after_model", [False, True])
def test_cambio_de_commit_impide_publicar(ai, gh, pr, run, tmp_path, after_model):
    write_event(tmp_path, run)
    stale = pr | {"head": {"sha": "nuevo"}}
    gh.side_effect = [pr, {"jobs": []}, [], pr if after_model else stale, stale]
    ai.http.return_value = reply({"candidates": [{"content": {"parts": [{"text": "Resumen"}]}}]})
    ai.main()
    assert ai.http.call_count == int(after_model)
    assert all(len(c.args) == 1 for c in gh.call_args_list)


@pytest.mark.parametrize("status", ["success", "failure"])
def test_flujo_completo_con_http_simulado(ai, pr, run, tmp_path, status):
    run["conclusion"] = status
    write_event(tmp_path, run)
    job = {"id": 10, "name": "CI", "steps": [], "conclusion": status}
    files = [{"filename": "app/main.py", "patch": "+ cambio"}]
    answer = {"candidates": [{"content": {"parts": [{"text": "Resumen"}]}}]}
    outputs = [reply(pr), reply({"jobs": [job]}), reply(files)]
    if status == "failure":
        outputs.append(BytesIO(b"AssertionError: fallo"))
    ai.http.side_effect = [
        *outputs,
        reply(pr),
        reply(answer),
        reply(pr),
        reply([]),
        reply({"id": 12}),
    ]
    ai.main()
    requests = [c.args[0] for c in ai.http.call_args_list]
    gemini = requests[-4]
    assert gemini.full_url == ai.API_URL
    assert gemini.get_header("Authorization") is None
    context = json.loads(json.loads(gemini.data)["contents"][0]["parts"][0]["text"])
    assert context["archivos"] == ["app/main.py"]
    assert ("errores" in context) == (status == "failure")
    for req in requests:
        if req is not gemini:
            assert req.full_url.startswith(f"https://api.github.com/repos/{REPO}/")
            assert req.get_header("X-goog-api-key") is None
    post = requests[-1]
    assert post.get_method() == "POST"
    assert post.full_url.endswith("/issues/7/comments")
    body = json.loads(post.data)["body"]
    assert body.startswith(ai.COMMENT_MARKER)
    assert "Resumen" in body
    assert URL in body


def test_cuota_agotada_no_publica(ai, gh, run, tmp_path, pr):
    write_event(tmp_path, run)
    gh.side_effect = [pr, {"jobs": []}, [], pr]
    ai.http.side_effect = HTTPError(ai.API_URL, 429, "Quota", {}, None)
    with pytest.raises(HTTPError) as error:
        ai.main()
    assert error.value.code == 429
    assert gh.call_count == 4


def test_cli_sin_pr_termina_sin_error(ai, tmp_path, run):
    run["pull_requests"] = []
    write_event(tmp_path, run)
    runpy.run_path(str(SCRIPT), run_name="__main__")
    ai.http.assert_not_called()


@pytest.mark.parametrize("error", [HTTPError(URL, 403, "", {}, None), ValueError("token-ficticio")])
def test_cli_falla_sin_filtrar_secretos(ai, tmp_path, run, error, capsys):
    write_event(tmp_path, run)
    ai.http.side_effect = error
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert exc.value.code == 1
    assert "token-ficticio" not in capsys.readouterr().out


def test_sanitize_sin_variables_de_entorno(ai, monkeypatch):
    monkeypatch.delenv("GH_TOKEN")
    monkeypatch.delenv("GEMINI_API_KEY")
    assert ai.sanitize("Sin credenciales") == "Sin credenciales"
