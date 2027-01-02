"""Pruebas del asistente de PR sin credenciales reales, red ni procesos externos."""

import importlib.util
import json
import runpy
import subprocess
from pathlib import Path
from unittest.mock import Mock, call
from urllib.error import HTTPError

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / ".github" / "scripts" / "ai_review.py"
REPO = "equipo/benchmark"
BOT = "github-actions[bot]"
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
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setattr(module.subprocess, "run", Mock(side_effect=AssertionError("gh real")))
    monkeypatch.setattr(module.urllib.request, "urlopen", Mock(side_effect=AssertionError("red")))
    return module


@pytest.fixture
def run():
    return {
        "id": 42,
        "head_sha": "abc",
        "html_url": URL,
        "pull_requests": [{"number": 7}],
        "conclusion": "success",
    }


def write_event(tmp_path, run):
    (tmp_path / "event.json").write_text(json.dumps({"workflow_run": run}), encoding="utf-8")


@pytest.fixture
def gh(ai, monkeypatch):
    client = Mock()
    monkeypatch.setattr(ai, "github", client)
    return client


def gemini_response(ai, data):
    request = ai.urllib.request.urlopen
    request.side_effect = None
    response = Mock()
    request.return_value.__enter__ = Mock(return_value=response)
    request.return_value.__exit__ = Mock(return_value=False)
    response.read.return_value = json.dumps(data).encode()
    return request


@pytest.mark.parametrize(
    "value", ["ghp_abc", "github_pat_abc", "AIzaXYZ", "Bearer abc", "PASSWORD=abc"]
)
def test_oculta_credenciales(ai, value):
    assert ai.sanitize(f"fallo {value} fin") == "fallo [REDACTADO] fin"


def test_cli_sin_shell(ai):
    command = ai.subprocess.run
    command.side_effect = None
    command.return_value.stdout = "datos"
    assert ai.github("pr", "view", "7") == "datos"
    command.assert_called_once_with(
        ["gh", "pr", "view", "7"], capture_output=True, text=True, check=True, timeout=30
    )


def test_fallo_cli_se_propaga(ai):
    ai.subprocess.run.side_effect = subprocess.CalledProcessError(1, ["gh"])
    with pytest.raises(subprocess.CalledProcessError):
        ai.github("pr", "view", "7")


def test_sin_clave_no_hay_peticion(ai, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        ai.ask_gemini({})
    ai.urllib.request.urlopen.assert_not_called()


@pytest.mark.parametrize(
    "response", [{}, {"candidates": [{"content": {"parts": [{"text": " "}]}}]}]
)
def test_gemini_sin_respuesta(ai, response):
    gemini_response(ai, response)
    with pytest.raises(RuntimeError, match="Gemini"):
        ai.ask_gemini({})


def test_peticion_y_respuesta_gemini(ai):
    parts = [{"thought": True, "text": "interno"}, {"text": "Primero"}, {"text": "Después"}]
    http = gemini_response(ai, {"candidates": [{"content": {"parts": parts}}]})
    context = {"titulo": "Añadir pruebas"}
    assert ai.ask_gemini(context) == "Primero\nDespués"
    request = http.call_args.args[0]
    assert request.get_method() == "POST"
    assert request.get_header("X-goog-api-key") == "clave-ficticia"
    assert "clave-ficticia" not in request.full_url
    assert json.loads(json.loads(request.data)["contents"][0]["parts"][0]["text"]) == context


def test_commit_obsoleto_no_descarga_diff(ai, gh, run):
    gh.return_value = '{"headRefOid":"nuevo"}'
    with pytest.raises(RuntimeError, match="reciente"):
        ai.get_context(REPO, 7, run)
    gh.assert_called_once()


def test_limites_y_redaccion_en_fallo(ai, gh, run):
    run["conclusion"] = "failure"
    pr = {
        "headRefOid": "abc",
        "title": "ghp_abc",
        "body": "a" * 2100,
        "files": [{"path": str(i)} for i in range(55)],
    }
    steps = [{"name": "Ruff", "conclusion": "success"}, {"name": "Pytest", "conclusion": "failure"}]
    jobs = {"jobs": [{"name": "Python checks", "conclusion": "failure", "steps": steps}]}
    gh.side_effect = [
        json.dumps(pr),
        "ghp_abc " + "x" * 17000,
        json.dumps(jobs),
        "y" * 7000 + " token=abc AssertionError",
    ]
    data = ai.get_context(REPO, 7, run)
    assert data["jobs"][0]["pasos_fallidos"] == ["Pytest"]
    assert data["cambios_truncados"] is True
    assert len(data["cambios"]) == 16000
    assert len(data["archivos"]) == 50
    assert len(data["descripcion"]) == 2000
    assert len(data["errores"]) == 6000
    assert data["errores"].endswith("[REDACTADO] AssertionError")
    assert "ghp_abc" not in json.dumps(data)
    assert "--log-failed" in gh.call_args.args


def test_actualiza_solo_comentario_propio_en_segunda_pagina(ai, gh, run):
    run["conclusion"] = "failure"
    human = {"id": 1, "user": {"login": "ana"}, "body": ai.COMMENT_MARKER}
    other = {"id": 2, "user": {"login": BOT}, "body": "Otro workflow"}
    previous = {"id": 3, "user": {"login": BOT}, "body": ai.COMMENT_MARKER + " anterior"}
    gh.side_effect = [json.dumps([[human, other], [previous]]), ""]
    ai.publish_comment(REPO, 7, run, "@ana <img> https://example.org ghp_abc")
    assert gh.call_count == 2
    args = gh.call_args.args
    assert args[:4] == ("api", "--method", "PATCH", f"repos/{REPO}/issues/comments/3")
    assert "CI fallida" in args[-1]
    assert all(value not in args[-1] for value in ("@ana", "<img", "example.org", "ghp_abc"))


@pytest.mark.parametrize("numbers", [[], [7, 8]])
def test_sin_pr_univoca_no_se_comenta(ai, gh, tmp_path, run, numbers):
    run["pull_requests"] = [{"number": n} for n in numbers]
    write_event(tmp_path, run)
    ai.main()
    gh.assert_not_called()
    ai.urllib.request.urlopen.assert_not_called()


@pytest.mark.parametrize("sha,state", [("nuevo", "OPEN"), ("abc", "CLOSED"), ("abc", "MERGED")])
def test_no_comenta_si_cambia_la_pr(ai, gh, run, tmp_path, monkeypatch, sha, state):
    write_event(tmp_path, run)
    monkeypatch.setattr(ai, "get_context", Mock(return_value={}))
    monkeypatch.setattr(ai, "ask_gemini", Mock(return_value="Resumen"))
    gh.return_value = json.dumps({"headRefOid": sha, "state": state})
    ai.main()
    gh.assert_called_once_with("pr", "view", "7", "--repo", REPO, "--json", "headRefOid,state")


def test_cuota_agotada_no_publica(ai, gh, run, tmp_path, monkeypatch):
    write_event(tmp_path, run)
    monkeypatch.setattr(ai, "get_context", Mock(return_value={}))
    ai.urllib.request.urlopen.side_effect = HTTPError(ai.API_URL, 429, "Quota", {}, None)
    with pytest.raises(HTTPError) as error:
        ai.main()
    assert error.value.code == 429
    gh.assert_not_called()


def test_exito_publica_un_resumen_sin_pedir_logs(ai, gh, run, tmp_path):
    write_event(tmp_path, run)
    pr = {"title": "API", "headRefOid": "abc", "body": None, "files": [{"path": "app/main.py"}]}
    gh.side_effect = [
        json.dumps(pr),
        "+ cambio",
        '{"jobs":[]}',
        '{"headRefOid":"abc","state":"OPEN"}',
        "[]",
        "",
    ]
    parts = [{"text": "Se actualiza la API."}]
    http = gemini_response(ai, {"candidates": [{"content": {"parts": parts}}]})
    ai.main()
    http.assert_called_once()
    request = json.loads(http.call_args.args[0].data)
    context = json.loads(request["contents"][0]["parts"][0]["text"])
    assert context["archivos"] == ["app/main.py"]
    assert "errores" not in context
    assert all("--log-failed" not in c.args for c in gh.call_args_list)
    endpoint = f"repos/{REPO}/issues/7/comments"
    assert gh.call_args_list[-2] == call("api", endpoint, "--paginate", "--slurp")
    args = gh.call_args.args
    assert args[:5] == ("api", "--method", "POST", endpoint, "-f")
    assert args[-1].startswith("body=" + ai.COMMENT_MARKER)
    assert "CI superada" in args[-1]
    assert "Se actualiza la API." in args[-1]
    assert URL in args[-1]


def test_cli_sin_pr_termina_sin_error(ai, tmp_path, run, capsys):
    run["pull_requests"] = []
    write_event(tmp_path, run)
    runpy.run_path(str(SCRIPT), run_name="__main__")
    assert "única Pull Request" in capsys.readouterr().out
    ai.subprocess.run.assert_not_called()


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (HTTPError(URL, 429, "Quota", {}, None), "HTTP de Gemini: 429"),
        (subprocess.CalledProcessError(1, ["gh"]), "API de GitHub"),
        (ValueError("JSON inválido"), "Error durante la revisión"),
    ],
)
def test_cli_devuelve_error_sin_publicar(ai, tmp_path, run, capsys, error, message):
    write_event(tmp_path, run)
    pr = {"title": "API", "headRefOid": "abc", "body": "", "files": []}
    ai.subprocess.run.side_effect = [
        Mock(stdout=json.dumps(pr)),
        Mock(stdout="+ cambio"),
        Mock(stdout='{"jobs":[]}'),
    ]
    if isinstance(error, HTTPError):
        ai.urllib.request.urlopen.side_effect = error
    else:
        ai.subprocess.run.side_effect = error
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert exc.value.code == 1
    output = capsys.readouterr().out
    assert message in output
    assert "clave-ficticia" not in output
    assert all(c.args[0][1] != "api" for c in ai.subprocess.run.call_args_list)
