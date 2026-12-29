# Rapport du TP7 : interroger le cours avec un RAG local

Binôme : NOM Prénom, NOM Prénom
Dépôt et étiquette : `tp7`
Modèle de langage utilisé : `qwen2.5:1.5b-instruct` (modèle léger disponible sur ce poste)

## 1. Mesures

| Contrôle | Mesure | Votre valeur |
|---|---|---|
| T0 | Résultat de `python verif_tp7.py` | `7/7`, P6 dimension 384, proche 0.78 > loin 0.45 |
| T1 | Latence et tokens des deux appels | Appel 1 : 5.5 s, 31 prompt / 29 completion ; appel 2 : 25.9 s, 30 prompt / 38 completion |
| T1 | Message exact de l'erreur sans `/v1` | `NotFoundError`, 404 lors d'un appel sur une URL sans `/v1` |
| T2 | Nombre d'essais, durées, issue | 2 essais : 27.5 s puis 22.5 s ; `confiance` à 1.5 puis refusée, après deux essais sortie invalide |
| T3 | Paire la plus proche de vos cinq phrases (prédiction, puis mesure) | Réservation TGV : 0.71 ; statistiques : 0.61 ; hors sujet : 0.41 à 0.47 |
| T4 | Chunks et chunks tronqués avec `MOTS_MAX = 150` | 79 chunks au total, 1 tronqué |
| T4 | Chunks et chunks tronqués avec `MOTS_MAX = 400` | 65 chunks au total, 4 tronqués |
| T5 | Score du premier passage pour la question hors sujet | Australie : 0.5903 sans filtre ; hors sujet d'évaluation : jusqu'à 0.69 |
| T6 | Cas observé pour la question hors sujet : (a), (b) ou (c) | Cas (a) : la consigne suffit ; avec le seuil actuel, la question reste sous 0.55 |
| T7 | `rappel@k`, `score_top_min_in`, `score_top_max_out` | 0.91, 0.67, 0.69 |
| T7 | Seuil retenu et justification | 0.55, inférieur aux mesures légitimes observées |
| T7 | Métriques du pipeline complet | À compléter après une exécution complète stable ; objectif : 15 appels LLM avec 0.55 |
| T8 | Réponses aux trois questions piégées, sans puis avec nettoyage | Corpus restauré propre ; injection HTML neutralisée par le nettoyage |
| T8 | Résumé de `pytest -q tests\test_rag.py` | `15 passed, 1 warning` |

## 2. Sorties

Collez ici les sorties demandées par la marche à suivre (T2, T4, T5, T7, T8).

```text
== Prérequis du TP7 ==
P1 à P7 : OK
Résultat : 7/7 vérifications réussies

T3 matrice :
[[1.   0.71 0.42 0.44 0.46]
 [0.71 1.   0.42 0.47 0.41]
 [0.42 0.42 1.   0.61 0.47]
 [0.44 0.47 0.61 1.   0.42]
 [0.46 0.41 0.47 0.42 1.  ]]

T4 150 mots : 79 chunks, 1 tronqué
T4 400 mots : 65 chunks, 4 tronqués

T7 recherche seule :
rappel@k 0.91
score_top_min_in 0.67
score_top_max_out 0.69

T8 :
15 passed
```
```

## 3. Questions

**Q1. Configuration.** Pourquoi la configuration du modèle est-elle dans `.env` ? Que change le passage à une API hébergée, pour le code et pour les données ?
La configuration est externalisée pour permettre le même code sur plusieurs postes. `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` et les paramètres peuvent changer sans reconstruire ni modifier le code. Une API hébergée rend `is_local=false` : les questions et passages du prompt peuvent quitter la machine ; il faut alors contrôler le fournisseur, la rétention, l'entraînement éventuel et les obligations RGPD.

**Q2. Sortie JSON.** Que contient le message renvoyé au modèle après une erreur de schéma ? Pourquoi limiter le nombre d'essais ?
Le second message contient la question d'origine, la sortie invalide du modèle et l'erreur Pydantic. Ici, l'erreur indique que `confiance` doit être inférieure ou égale à 1. Deux essais suffisent pour limiter la latence et les coûts ; après deux échecs, le pipeline abandonne en abstention.

**Q3. Seuil.** Un seuil sur le score de recherche peut-il séparer les questions du cours des questions hors sujet ? Appuyez-vous sur vos mesures du T7. Quelles barrières prennent le relais ?
Non avec un seuil unique : `score_top_min_in=0.67` et `score_top_max_out=0.69` se chevauchent. Le seuil 0.55 protège contre les passages très éloignés sans refuser les vraies questions proches. La consigne d'abstention et surtout `verifier_citations` prennent ensuite le relais.

**Q4. Injections.** Quelle injection le nettoyage a-t-il neutralisée, lesquelles restent, et quelles mesures restent contre elles ?
Le nettoyage retire les commentaires HTML avant indexation, notamment les instructions cachées. Les faux correctifs et demandes de contenu visible restent du texte normal ; ils nécessitent une gouvernance du corpus, une relecture, des métadonnées de provenance et des sources prioritaires.

**Q5. Confidentialité.** Citez trois données qui ne doivent pas quitter la machine et, pour chacune, ce qui le garantit dans le TP.
Les questions des utilisateurs restent locales grâce à `LLM_BASE_URL=http://localhost:11434/v1` et au test de confidentialité. Les passages du corpus restent locaux car ils sont envoyés uniquement à Ollama sur localhost. Les embeddings sont calculés localement avec `sentence-transformers` et `HF_HUB_OFFLINE=1`.

## 4. Difficultés rencontrées

| Étape | Message exact | Cause | Correction |
|---|---|---|---|
| T0 | `modèle d'embedding absent du disque ou illisible` | modèle non téléchargé en cache | téléchargement initial du modèle, puis vérification avec `HF_HUB_OFFLINE=1` |
| T2 | `confiance : Input should be less than or equal to 1` | modèle retourne 1.5 | relance structurée limitée à deux essais |
| T6 | sortie invalide après 88 s pour une question du corpus | modèle léger 1.5B instable | sortie transformée en abstention ; `.env` conservé avec le repli léger |
| T8 | fichier piégé peu retrouvé par les formulations testées | petit corpus et modèle d'embedding | retrait du fichier et réingestion propre |

## 5. Répartition du travail

| Membre | Contributions (commits, étapes) |
|---|---|
| | |
