# TP6 : conteneuriser l'API et la deployer avec Docker Compose

**Module :** Developpement et deploiement d'applications intelligentes
**Auteur :** A. Larhlimi
**Seance :** semaine 6, TP de 3 h, en binome

## Contexte

Votre API de sentiment FastAPI fonctionne sur votre poste. Elle peut toutefois echouer sur celui d'un collegue ou sur un serveur : version de Python differente, dependance absente, chemin de fichier propre a la machine, port deja utilise, ou modele absent.

Ce TP resout le probleme du « ca marche chez moi ». Vous empaquetez l'API dans une image Docker reproductible, vous lancez cette image dans un conteneur, puis vous decrivez l'ensemble de la pile dans Docker Compose : API FastAPI, interface Streamlit et, facultativement, MLflow.

Vous ne reecrivez pas l'API : vous la rendez deployable.

## Objectif

A la fin du TP, vous savez et prouvez par une mesure ou un test :

| Objectif | Preuve attendue |
| --- | --- |
| Construire une image de l'API | `GET /health` repond 200 depuis l'hote |
| Exploiter le cache Docker | Un changement dans `api/` reconstruit vite et laisse les couches de dependances `CACHED` |
| Produire une image sure | Utilisateur non root, `.env` absent, `.venv` absent, conteneur `healthy` |
| Externaliser la configuration | `MODEL_PATH`, les ports et le niveau de log changent sans reconstruction |
| Orchestrer plusieurs services | `docker compose up --wait` demarre `api` puis `ui` |
| Valider automatiquement | `python scripts/smoke_test.py` affiche 9/9 et pytest passe |

## Prerequis

Le depot est dans l'etat de fin du TP5 :

- l'API et ses tests passent ;
- le modele existe dans `models/` ;
- Docker Desktop ou Docker Engine est installe et demarre ;
- Docker Compose v2 est disponible ;
- Python 3.10 ou plus est installe.

Verifier les outils :

```powershell
$PSVersionTable.PSVersion
docker version
docker compose version
docker info --format "{{.OSType}}"
python --version
git --version
```

Docker doit utiliser le moteur Linux. Sous Windows, Docker Desktop doit afficher `Engine running`.

## Deroule suggere

| Etape | Duree | Travail | Controle |
| --- | --- | --- | --- |
| T1-T2 | 20 min | Installer le kit et rendre `MODEL_PATH` configurable | T1-T2 |
| T3-T5 | 45 min | Dockerfile v1, `.dockerignore`, cache, Dockerfile v2 | T3-T5 |
| T6-T7 | 20 min | Conteneur manuel et construction en deux etapes | T6-T7 |
| T8-T11 | 60 min | Compose, UI, configuration et profil MLflow | T8-T11 |
| T12-T13 | 25 min | Test de reception, tests et versionnement | T12-T13 |
| T14 | 10 min | Rapport final | T14 |

Les premiers telechargements d'images peuvent etre lents : pretelechargez Python et MLflow avant la seance si possible.

## Travail demande

### T1 : appliquer le kit et constater l'etat de depart

Copiez ou appliquez le kit fourni par l'enseignant, puis installez la configuration locale :

```powershell
python appliquer_tp6.py --check
python appliquer_tp6.py
Copy-Item .env.example .env
pytest -q tests/test_api.py
pytest -q tests/test_tp6_conformite.py
```

`python appliquer_tp6.py` doit ajouter les fichiers TP6 sans ecraser un fichier deja modifie.

**Controle T1 :**

- [ ] le kit est applique ;
- [ ] `.env` est cree localement ;
- [ ] les tests initiaux sont mesures avant les modifications.

### T2 : rendre le chemin du modele configurable

Dans `api/model.py`, lire `MODEL_PATH` depuis les variables d'environnement :

```python
MODEL_PATH = Path(os.getenv("MODEL_PATH", "models/model.joblib"))
```

La fonction `load_model()` doit accepter un chemin optionnel, charger le fichier avec `joblib`, puis journaliser le chemin charge.

Ne modifiez pas le modele ni les endpoints FastAPI.

**Controle T2 :**

- [ ] `MODEL_PATH` est configurable ;
- [ ] le chemin de l'hote est distinct du chemin du conteneur ;
- [ ] les tests existants restent verts.

### T3 : premier Dockerfile et contexte de build

Creer un premier Dockerfile naive :

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Construire l'image avant puis apres la creation de `.dockerignore` :

```powershell
docker build -f Dockerfile -t sentiment-api:v1 . --progress=plain
docker run --rm --entrypoint sh sentiment-api:v1 -c "ls -a /app"
```

Creer `.dockerignore` pour exclure au moins :

- `.git`, `.venv`, `venv`, `.pytest_cache`, `__pycache__` ;
- `.env` ;
- `models/`, `data/`, `tests/` ;
- documentation, dossiers `docs/` et fichiers Docker Compose.

Sauvegarder cette version dans `etapes/Dockerfile.v1`.

**Controle T3 :**

- [ ] deux tailles de contexte sont relevees ;
- [ ] `.env` et `.venv` ont ete observes dans la mauvaise image ;
- [ ] `.dockerignore` est cree ;
- [ ] les 4 tests `dockerignore_exclut` passent.

### T4 : mesurer le cache de la version 1

Mesurer :

```powershell
docker image ls sentiment-api
docker history sentiment-api:v1
(Measure-Command { docker build -f etapes\Dockerfile.v1 -t sentiment-api:v1 . | Out-Null }).TotalSeconds
```

Ajouter un commentaire a `api/main.py`, reconstruire, puis restaurer le fichier.

**Controle T4 :**

- [ ] taille de l'image relevee ;
- [ ] temps de reconstruction a froid releve ;
- [ ] temps apres modification du code releve ;
- [ ] le rapport explique pourquoi toutes les dependances sont reinstalles.

### T5 : Dockerfile v2, cache et securite

La version 2 doit :

- installer les dependances avant de copier `api/` ;
- utiliser `PIP_NO_CACHE_DIR=1` ;
- definir `MODEL_PATH=/models/model.joblib` ;
- creer et utiliser `appuser`, UID `10001` ;
- declarer `EXPOSE 8000` ;
- ajouter un `HEALTHCHECK` appelant `/health`.

Mesurer une reconstruction apres modification du code, puis apres modification de `requirements.txt`.

Sauvegarder cette version dans `etapes/Dockerfile.v2`.

**Controle T5 :**

- [ ] le temps apres modification du code est inferieur a 5 s ;
- [ ] le changement de `requirements.txt` invalide l'installation ;
- [ ] les tests de cache, utilisateur non root et healthcheck passent.

### T6 : lancer l'API manuellement

Monter le modele en lecture seule :

```powershell
docker run -d --name api-tp6 -p 8000:8000 `
  -v "${PWD}/models:/models:ro" sentiment-api:v2
```

Verifiez `/health`, `/predict`, les logs, `docker exec ... id` et l'etat Docker `healthy`.

Reproduisez ensuite les deux pannes :

1. lancer l'image sans le volume du modele ;
2. remplacer `--host 0.0.0.0` par `--host 127.0.0.1`.

**Controle T6 :**

- [ ] `/health` repond et le conteneur est healthy ;
- [ ] `/predict` fonctionne ;
- [ ] l'utilisateur est `appuser` ;
- [ ] les deux pannes sont reproduites et expliquees.

### T7 : construction en deux etapes

Creer `Dockerfile` avec deux etapes nommees :

- `builder` : cree `/opt/venv` et installe les dependances ;
- `runtime` : copie uniquement `/opt/venv` et `api/`.

Construire `sentiment-api:v3` et mesurer sa taille.

**Controle T7 :**

- [ ] l'image finale fonctionne avec le modele monte ;
- [ ] sa taille est relevee ;
- [ ] le test `construction_en_deux_etapes` passe.

### T8 : premier service Docker Compose

Creer `docker-compose.yml` avec le service `api`, un mappage de port configurable, le volume du modele, un reseau prive, une politique de redemarrage et un healthcheck.

```powershell
docker compose config
docker compose up -d --build --wait api
docker compose ps
curl.exe -s http://localhost:8000/health
docker compose down
```

**Controle T8 :**

- [ ] `docker compose config` reussit ;
- [ ] `api` demarre healthy ;
- [ ] le port est publie ;
- [ ] `models/model.joblib` existe sur l'hote.

### T9 : ajouter l'interface Streamlit

Ajouter `ui/Dockerfile` et le service `ui` dans Compose.

- `API_URL` vaut `http://api:8000` ;
- `ui` depend de `api` avec `condition: service_healthy` ;
- les deux services sont sur le reseau `backend`.

Provoquer ensuite une panne en donnant un chemin de modele inexistant, puis restaurer la configuration.

**Controle T9 :**

- [ ] les services `api` et `ui` sont healthy ;
- [ ] l'interface communique avec l'API ;
- [ ] `ui` ne demarre pas quand `api` est unhealthy.

### T10 : configuration externe et logs

Changer `UVICORN_LOG_LEVEL` dans `.env`, puis redemarrer Compose.

Verifiez :

- que le conteneur est recree ;
- que les journaux d'acces disparaissent au niveau `warning` ;
- que `MODEL_PATH` et `UVICORN_LOG_LEVEL` sont visibles dans `docker compose exec api env`.

**Controle T10 :**

- [ ] les variables changent sans reconstruction ;
- [ ] les ports sont configurables sans modifier Compose ;
- [ ] aucune cle ou secret n'est ajoute au Dockerfile.

### T11 : service facultatif MLflow

Ajouter MLflow avec `profiles: ["tracking"]` et un volume nomme `mlflow-data`.

```powershell
docker compose up -d --wait
docker compose ps
docker compose --profile tracking up -d mlflow
docker compose --profile tracking down
docker volume ls
```

**Controle T11 :**

- [ ] MLflow n'est pas demarre sans son profil ;
- [ ] MLflow repond HTTP 200 ;
- [ ] son volume est conserve apres `down`.

### T12 : test de reception

Le script `scripts/smoke_test.py` doit verifier automatiquement :

1. le demarrage Compose ;
2. `/health` ;
3. le modele charge ;
4. un `/predict` positif ;
5. un `/predict` negatif ;
6. le texte vide en 422 ;
7. l'interface Streamlit ;
8. l'utilisateur non root ;
9. l'absence de `.env` dans l'image.

**Controle T12 :**

- [ ] `python scripts/smoke_test.py` affiche `9/9` ;
- [ ] `pytest -q` passe ;
- [ ] les sorties sont copiees dans le rapport.

### T13 : versionnement

Ne versionnez jamais `.env` ni les fichiers `models/*.joblib`.

Versionnez au minimum :

- `Dockerfile`, `.dockerignore`, `docker-compose.yml` ;
- `.env.example`, `.gitignore` ;
- `api/`, `ui/`, `scripts/`, `tests/`, `docs/` ;
- `etapes/Dockerfile.v1`, `etapes/Dockerfile.v2`.

Puis creez un commit contenant TP6 et poussez le tag `tp6`.

**Controle T13 :**

- [ ] `.env` n'apparait pas dans `git status` ;
- [ ] le commit TP6 est present ;
- [ ] le tag `tp6` est pousse.

### T14 : rapport

Completez `docs/RAPPORT_TP6.md` avec :

- les mesures effectives de taille et de temps ;
- la sortie complete du test de reception ;
- les difficultes rencontrees ;
- les commandes utiles ;
- la repartition du travail ;
- les reponses aux cinq questions Q1 a Q5.

**Controle T14 :**

- [ ] les mesures viennent de vos propres executions ;
- [ ] les questions sont appuyees sur des observations ;
- [ ] le rapport est pousse.

## Questions de comprehension

Repondez dans le rapport avec quelques lignes par question.

**Q1. Cache.**
Dans la version 1, modifier un commentaire dans `api/main.py` relance l'installation des dependances. Dans la version 2, non. Expliquez le mecanisme precis produit par l'ordre des couches. Que se passe-t-il si `requirements.txt` change ?

**Q2. Reseau.**

1. Pourquoi l'API doit-elle ecouter sur `0.0.0.0` dans le conteneur alors qu'on lance souvent l'API sur `127.0.0.1` sur la machine hote ?
2. Pourquoi `API_URL` vaut-elle `http://api:8000` dans le service `ui` et non `http://localhost:8000` ?

**Q3. Construction en plusieurs etapes.**
Votre image v3 est-elle plus petite que la v2 ? Appuyez-vous sur les tailles relevees. Qu'est-ce qui occupe l'essentiel de l'image ? Dans quel cas une construction en deux etapes reduit-elle fortement la taille ?

**Q4. Modele.**
Ici, le modele est monte en volume au lieu d'etre copie dans l'image. Donnez deux avantages et deux inconvenients de ce choix. Dans quelle situation de production prefereriez-vous embarquer le modele dans l'image ?

**Q5. Hygiene et secrets.**
Citez deux risques concrets de la version 1 sans `.dockerignore`, appuyez-vous sur vos observations dans T3. Si l'API appelait un service externe avec une cle secrete, comment fourniriez-vous cette cle sans l'ecrire dans l'image ou dans Git ?

## Livrables

Tout doit etre present dans le depot du binome, sur `main`, pousse avec le tag `tp6`.

- [ ] `Dockerfile` final en deux etapes ;
- [ ] `.dockerignore` ;
- [ ] `docker-compose.yml` avec `api`, `ui` et `mlflow` sous le profil `tracking` ;
- [ ] `api/model.py` avec `MODEL_PATH` configurable ;
- [ ] `.env.example` sans secret reel ;
- [ ] `.gitignore` contenant `.env` ;
- [ ] `etapes/Dockerfile.v1` et `etapes/Dockerfile.v2` ;
- [ ] `ui/Dockerfile` ;
- [ ] `scripts/smoke_test.py` ;
- [ ] `tests/test_tp6_conformite.py` ;
- [ ] `docs/RAPPORT_TP6.md` complet ;
- [ ] test de reception 9/9 ;
- [ ] pytest vert ;
- [ ] commit TP6 et tag `tp6` pousses.

**Ne rendez jamais :** `.env`, `models/*.joblib`, les caches locaux, les volumes Docker ou les secrets.

## Bareme

| Partie | Points |
| --- | --- |
| T1-T2 : kit applique et `MODEL_PATH` configurable | 2 |
| T3-T4 : `.dockerignore`, Dockerfile v1, contexte et cache | 2 |
| T5-T6 : Dockerfile v2, conteneur lance a la main | 3 |
| T7 : construction en deux etapes et mesure de taille | 1 |
| T8-T11 : Compose, UI, configuration et profil tracking | 4 |
| T12 : test de reception 9/9 et tests conformes | 3 |
| Rapport : mesures coherentes et difficultes documentees | 1 |
| Questions Q1 a Q5 | 4 |
| **Total** | **20** |

Une extension reussie peut rapporter jusqu'a 1 point de bonus, sans depasser 20.

## Extension facultative : image autonome

Produisez `sentiment-api:autonome` avec un second fichier `Dockerfile.autonome`.

Contraintes :

- partir de `sentiment-api:tp6` ;
- embarquer `models/model.joblib` dans l'image ;
- faire appartenir le modele a `appuser` ;
- prouver que le conteneur fonctionne sans `-v` :

```powershell
docker run -d --name api-autonome -p 8002:8000 sentiment-api:autonome
curl.exe -s http://localhost:8002/health
```

Expliquez pourquoi une premiere tentative echoue avec `.dockerignore`, puis comment vous resolvez ce probleme sans supprimer `models/` de `.dockerignore`.

## Pieges Windows

| Piege | Correction |
| --- | --- |
| `curl` est un alias PowerShell | Utiliser `curl.exe` ou `Invoke-RestMethod` |
| `echo "A=1" > .env` produit souvent du UTF-16 | Creer `.env` avec `Ecrire` ou un editeur en UTF-8 sans BOM |
| Les guillemets JSON sont manipules par PowerShell | Utiliser `Invoke-RestMethod -Body '{"text":"..."}'` |
| Un fichier `models/` absent est cree vide par Docker | Verifier `Test-Path models\model.joblib` |
| Docker Desktop n'est pas demarre | Attendre `Engine running` |
| Le port 8000 est deja utilise | Trouver le processus avec `Get-NetTCPConnection -LocalPort 8000 -State Listen` |

## Regles de fonctionnement

- Travail en binome : chaque membre pousse au moins un commit.
- Le rapport contient vos mesures, pas seulement les ordres de grandeur donnes.
- Documentez une panne avec son message exact, sa cause et sa correction.
- Ne poussez ni `.env`, ni les secrets, ni les fichiers `.joblib`.
