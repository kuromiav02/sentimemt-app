#!/usr/bin/env python
"""Test de réception du TP6."""

from __future__ import annotations

import argparse
import json
import subprocess
import time
import urllib.error
import urllib.request
from http.client import RemoteDisconnected


def run(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, text=True, capture_output=True, check=check)


def get(url: str) -> tuple[int, dict | list | str]:
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = response.read()
            if not data:
                return response.status, ""
            try:
                return response.status, json.loads(data)
            except json.JSONDecodeError:
                return response.status, data.decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        data = error.read()
        return error.code, json.loads(data) if data else ""
    except (RemoteDisconnected, urllib.error.URLError, TimeoutError):
        return 0, ""


def post(url: str, text: str) -> tuple[int, dict]:
    request = urllib.request.Request(
        url,
        data=json.dumps({"text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()

    checks: list[tuple[str, bool]] = []

    run("docker", "compose", "down")
    up_args = ["docker", "compose", "up", "-d", "--wait"]
    if not args.no_build:
        up_args.append("--build")
    up = subprocess.run(up_args, text=True)
    checks.append(("démarrage up --wait", up.returncode == 0))

    status, health = get("http://127.0.0.1:8000/health")
    checks.append(("health HTTP 200", status == 200))
    checks.append(("modèle chargé", isinstance(health, dict) and "TP2" in health.get("model", "")))

    positive_status, positive = post(
        "http://127.0.0.1:8000/predict",
        "Excellent produit, livraison rapide, je recommande vivement",
    )
    negative_status, negative = post(
        "http://127.0.0.1:8000/predict",
        "Produit cassé et service client injoignable, à fuir",
    )
    checks.append(("predict positif", positive_status == 200 and positive.get("label") == "POSITIVE"))
    checks.append(("predict négatif", negative_status == 200 and negative.get("label") == "NEGATIVE"))

    empty_status, _ = post("http://127.0.0.1:8000/predict", "")
    checks.append(("texte vide refusé en 422", empty_status == 422))

    ui_status = 0
    for _ in range(10):
        ui_status, _ = get("http://127.0.0.1:8501/")
        if ui_status == 200:
            break
        time.sleep(1)
    checks.append(("interface Streamlit", ui_status == 200))

    ident = run("docker", "compose", "exec", "-T", "api", "id")
    checks.append(("utilisateur non root", "uid=10001" in ident.stdout))

    inspect_image = run("docker", "compose", "exec", "-T", "api", "test", "-e", "/.env", check=False)
    checks.append(("aucun .env dans l'image", inspect_image.returncode != 0))

    if not args.keep:
        run("docker", "compose", "down")

    successes = sum(ok for _, ok in checks)
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}: {name}")
    print(f"Résultat : {successes}/{len(checks)} vérifications réussies")
    return 0 if successes == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
