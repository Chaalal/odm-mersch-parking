# Stationnement à Mersch – test technique OdM (MMTP)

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

Sans uv : `python -m venv .venv`, l'activer, puis `pip install -r requirements.txt`

## Reproduire l'analyse

```bash
git pull                                                      # récupérer les derniers relevés P+R
uv run python scripts/01_download_datapublic.py --big         # jeux data.public.lu (+ GeoPackage 312 Mo)
uv run python scripts/04_inspect_and_extract.py               # aperçu des fichiers + extrait MMTP de Mersch
uv run python scripts/06_parking_national.py                  # surfaces de stationnement par commune
uv run python scripts/05_build_tables.py                      # tables propres population / véhicules / stationnement
# puis ouvrir notebooks/analyse_mersch.ipynb et « Run All »
```

La collecte P+R (`scripts/02_collect_pr_occupancy.py`) tourne en continu sur GitHub Actions et enregistre ses relevés
dans `data/raw/pr_cfl/` : inutile de la lancer en local, un `git pull` suffit pour récupérer les données.

## Structure

```
scripts/      collecte et préparation (numérotés dans l'ordre d'exécution)
notebooks/    analyse et livrable
data/raw/     données brutes + manifest.json (source, licence, date de récupération)
data/processed/
output/       figures / export HTML du notebook
```
