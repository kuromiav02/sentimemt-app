"""Raccord entre l'API et le modèle entraîné au TP2.

L'API n'entraîne rien et ne connaît pas scikit-learn : elle appelle la fonction
predict() de src/predict.py, qui charge models/sentiment.joblib une seule fois.
"""
import logging
import os
from pathlib import Path
from typing import Literal, TypedDict

import joblib

from src.predict import charger_modele

logger = logging.getLogger("uvicorn.error")

MODEL_PATH = Path(os.getenv("MODEL_PATH", "models/sentiment.joblib"))
_modele = None

SEUIL_ABSTENTION = 0.70
ETIQUETTES_MODELE: dict[str, Literal["POSITIVE", "NEGATIVE"]] = {
    "positive": "POSITIVE",
    "negative": "NEGATIVE",
}


class ApiPrediction(TypedDict):
    label: Literal["POSITIVE", "NEGATIVE", "INDETERMINE"]
    score: float
    text: str


class SentimentClassifier:
    """Enveloppe du modèle TP2 avec l'interface attendue par l'API."""

    model_name = "tfidf-logreg (TP2, models/sentiment.joblib)"

    def __init__(self, pipeline=None) -> None:
        if pipeline is None:
            pipeline = _modele
        if pipeline is None:
            pipeline = load_model()
            if isinstance(pipeline, SentimentClassifier):
                pipeline = _modele
        classes = {str(label).lower() for label in pipeline.classes_}
        if classes != set(ETIQUETTES_MODELE):
            raise ValueError(f"Classes du modèle non prises en charge : {sorted(classes)}")

    def predict(self, text: str) -> ApiPrediction:
        """Renvoie le verdict, la confiance et un aperçu du texte."""
        pipeline = _modele
        if pipeline is None:
            raise RuntimeError("Modèle non chargé")
        etiquette = str(pipeline.predict([text])[0]).lower()
        score = float(pipeline.predict_proba([text]).max())
        mapped_label = ETIQUETTES_MODELE[etiquette]
        label = mapped_label if score >= SEUIL_ABSTENTION else "INDETERMINE"
        return {"label": label, "score": round(score, 4), "text": text[:100]}


def load_model(path: Path | None = None) -> SentimentClassifier:
    """Charge le modèle depuis le chemin fourni ou depuis MODEL_PATH."""
    global _modele
    chemin = Path(path) if path else MODEL_PATH
    if path is None and str(chemin).replace("\\", "/") == "models/sentiment.joblib":
        _modele = charger_modele()
    else:
        _modele = joblib.load(chemin)
    logger.info("Modèle chargé depuis %s", chemin)
    return SentimentClassifier(_modele)
