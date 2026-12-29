"""Tests de conformité structurelle du TP6."""

import re
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]


def texte(nom: str) -> str:
    return (RACINE / nom).read_text(encoding="utf-8")


def test_dockerfile_present():
    assert (RACINE / "Dockerfile").is_file()


def test_dockerignore_present():
    assert (RACINE / ".dockerignore").is_file()


def test_dockerignore_exclut_git():
    assert ".git" in texte(".dockerignore")


def test_dockerignore_exclut_venv():
    assert ".venv" in texte(".dockerignore")


def test_dockerignore_exclut_env():
    assert ".env" in texte(".dockerignore")


def test_dockerignore_exclut_modeles():
    assert "models/" in texte(".dockerignore")


def test_dockerignore_exclut_tests():
    assert "tests/" in texte(".dockerignore")


def test_construction_en_deux_etapes():
    dockerfile = texte("Dockerfile")
    assert dockerfile.count("FROM ") >= 2
    assert "AS builder" in dockerfile
    assert "AS runtime" in dockerfile
    assert "COPY --from=builder" in dockerfile


def test_cache_dependances_avant_code():
    dockerfile = texte("Dockerfile")
    assert dockerfile.index("COPY requirements.txt") < dockerfile.index("RUN pip install")


def test_pip_sans_cache():
    assert "PIP_NO_CACHE_DIR=1" in texte("Dockerfile")


def test_utilisateur_non_root():
    dockerfile = texte("Dockerfile")
    assert "useradd" in dockerfile
    assert "USER appuser" in dockerfile


def test_healthcheck_present():
    dockerfile = texte("Dockerfile")
    assert "HEALTHCHECK" in dockerfile
    assert "/health" in dockerfile


def test_commmande_forme_exec():
    dockerfile = texte("Dockerfile")
    assert 'CMD ["uvicorn"' in dockerfile


def test_compose_present():
    assert (RACINE / "docker-compose.yml").is_file()


def test_compose_valide():
    with (RACINE / "docker-compose.yml").open(encoding="utf-8") as fichier:
        compose = yaml.safe_load(fichier)
    assert "api" in compose["services"]
    assert "ui" in compose["services"]


def test_compose_depends_on_health():
    compose = texte("docker-compose.yml")
    assert "condition: service_healthy" in compose


def test_compose_volume_modele():
    compose = texte("docker-compose.yml")
    assert "./models:/models:ro" in compose


def test_compose_reseau():
    assert "networks:" in texte("docker-compose.yml")


def test_compose_mlflow_profil():
    compose = texte("docker-compose.yml")
    assert 'profiles: ["tracking"]' in compose
    assert "mlflow-data:/mlflow" in compose


def test_env_example_present():
    env = texte(".env.example")
    assert "API_PORT=8000" in env
    assert "UVICORN_LOG_LEVEL=info" in env


def test_gitignore_ignore_env():
    assert re.search(r"^\.env$", texte(".gitignore"), re.MULTILINE)
