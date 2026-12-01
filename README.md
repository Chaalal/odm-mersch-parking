# Stationnement à Mersch – test technique OdM (MMTP)

> « La situation est intenable, les gens ne trouvent pas de place. » Ont-ils raison ?

Destinataire : conseiller senior MMTP préparant sa réponse à la commune.
Toutes les données utilisées sont librement réutilisables (data.public.lu : CC0 / licences ouvertes ; OpenStreetMap : ODbL).

## Installation (Windows / macOS / Linux)

Avec [uv](https://docs.astral.sh/uv/) (recommandé, rapide, verrouille les versions) :

```bash
# 1. installer uv (une fois)
#    macOS/Linux : curl -LsSf https://astral.sh/uv/install.sh | sh
#    Windows     : powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# 2. dans le dossier du projet
uv sync                      # crée .venv et installe les dépendances (génère uv.lock)
uv run jupyter lab           # ouvre JupyterLab
```

Sans uv : `python -m venv .venv`, l'activer, puis `pip install -e .`

## Reproduire l'analyse

```bash
uv run python scripts/02_collect_pr_occupancy.py --loop 600   # À LANCER EN PREMIER (voir ci-dessous)
uv run python scripts/01_download_datapublic.py --big         # jeux data.public.lu (+ GeoPackage 312 Mo)
uv run python scripts/03_osm_mersch.py                        # limite communale + parkings OSM
# puis notebooks/analyse_mersch.ipynb
```

### Collecte P+R : pourquoi la lancer tout de suite
L'API CFL ne donne que l'occupation **instantanée** du P+R de la gare de Mersch (405 places).
Une série temporelle n'existe que si on la collecte soi-même → chaque jour sans collecte est perdu.
Deux options :
- **GitHub Actions** (recommandé) : pousser ce dépôt sur GitHub, le workflow `.github/workflows/collect_pr.yml`
  relève toutes les 15 min et commit le CSV, même portable éteint.
- **Local** : `--loop 600` dans un terminal laissé ouvert (s'arrête si la machine se met en veille).

## Structure

```
scripts/      collecte et préparation (numérotés dans l'ordre d'exécution)
notebooks/    analyse et livrable
data/raw/     données brutes + manifest.json (source, licence, date de récupération)
data/processed/
output/       figures / export HTML du notebook
```
