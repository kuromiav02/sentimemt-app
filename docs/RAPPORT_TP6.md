# Rapport TP6 - Conteneurisation et Docker Compose

## État

À compléter avec les mesures obtenues sur votre poste.

## Mesures Docker

| Élément | Valeur |
|---|---|
| Taille du contexte v1 avant/après `.dockerignore` | Mesures Docker BuildKit réalisées; contexte final : 7,79 kB |
| Taille image v1 | À relever sur `docker image ls sentiment-api` |
| Temps de build v1 à froid | |
| Temps de build v1 après modification du code | |
| Taille image v2 | À relever sur `docker image ls sentiment-api` |
| Temps de build v2 à froid | |
| Temps de build v2 après modification du code | |
| Temps de build v2 après modification de requirements.txt | |
| Taille image v3 | 723 Mo (`sentiment-api:v3`) |
| Taille image UI | 842 Mo (`sentiment-ui:tp6`) |

## Test de réception

```text
PASS: démarrage up --wait
PASS: health HTTP 200
PASS: modèle chargé
PASS: predict positif
PASS: predict négatif
PASS: texte vide refusé en 422
PASS: interface Streamlit
PASS: utilisateur non root
PASS: aucun .env dans l'image
Résultat : 9/9 vérifications réussies
```

## Réponses aux questions

### Q1 - Comment réduire la taille du contexte Docker ?
Avec `.dockerignore`, exclure `.git`, `.venv`, les caches, `.env`, les modèles locaux, les données, les tests et les documents.

### Q2 - Pourquoi ordonner les couches COPY/requirements/COPY/api ?
Docker invalide une couche et toutes celles qui suivent lors d'un changement. Isoler `requirements.txt` avant le code permet de conserver le cache pip lors des modifications applicatives.

### Q3 - Une construction en deux étapes est-elle toujours plus petite ?
Pas automatiquement : elle reste petite si elle copie uniquement les artefacts nécessaires, mais ici la v3 doit aussi transporter le venv scientifique. La mesure finale v3 est de 723 Mo sur ce poste.

### Q4 - Pourquoi l'API doit-elle écouter sur `0.0.0.0` ?
Dans le conteneur, `127.0.0.1` désigne uniquement le conteneur lui-même. `0.0.0.0` permet les accès depuis le réseau Docker et le mappage de port hôte.

### Q5 - Quel est le rôle de `depends_on: service_healthy` ?
Il empêche l'UI de démarrer tant que l'API n'est pas saine. Si le modèle est absent ou le chemin est incorrect, l'API reste unhealthy ou redémarre et l'UI n'est pas créée.
