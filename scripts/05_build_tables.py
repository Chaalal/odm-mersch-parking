"""Construit des tables propres et homogènes à partir des fichiers bruts hétérogènes.

Sorties (data/processed/) :
    population_localite.csv  – date, commune, localité, population (RNPP, trimestriel 2019→)
    vehicules_localite.csv   – date, localité, catégorie, carburant, total / personne physique / morale (SNCA)
    voitures_commune.csv     – voitures particulières par commune et par date, rapportées à la population
    stationnement_commune.csv – surfaces de stationnement (m²) par commune (MMTP 2022), si l'extrait national existe

Pièges gérés : fichiers Excel sans extension, encodages latin-1 / utf-8 avec BOM, colonne LOCALITE_CODE
ajoutée fin 2024, noms de localités en majuscules sans accents côté SNCA.
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data/raw", ROOT / "data/processed"


def norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9()]+", " ", s.upper()).strip()


# Orthographes de communes qui diffèrent entre sources (MMTP en allemand / coquilles) → nom RNPP normalisé
COMMUNE_ALIASES = {
    "LUXEMBURG": "LUXEMBOURG", "KAEERJENG": "KAERJENG", "TROISVERSAGES": "TROISVIERGES",
    "RUMELDANGE": "RUMELANGE", "VALLE DE L ERNZ": "VALLEE DE L ERNZ", "GOUSSBUS WAL": "GROUSSBUS WAL",
}


def norm_commune(s) -> str:
    k = norm(s)
    return COMMUNE_ALIASES.get(k, k)


def read_any(path: Path, **kw) -> pd.DataFrame:
    head = path.read_bytes()[:4]
    if head.startswith(b"PK"):                       # xlsx (zip) quelle que soit l'extension
        return pd.read_excel(path, engine="openpyxl", **kw)
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(path, encoding=enc, sep=None, engine="python", **kw)
        except UnicodeDecodeError:
            continue
    raise ValueError(path)


# --- 1. Population par localité --------------------------------------------------------
pop_dir = RAW / "registre-national-des-personnes-physiques-rnpp-population-par-localite-population-per-locality"
frames = []
for f in sorted(pop_dir.glob("Extrait*")):
    m = re.search(r"(\d{4})(?:\.(\d{2})\.(\d{2}))?", f.name.rsplit(" - ", 1)[-1])
    if not m or (f.suffix == ".csv" and (pop_dir / f.name.replace(".csv", ".xlsx")).exists()):
        continue
    date = f"{m[1]}-{m[2]}-{m[3]}" if m[2] else f"{m[1]}-01-01"
    d = read_any(f)
    d.columns = [c.strip().upper() for c in d.columns]
    d = d[["COMMUNE", "LOCALITE", "POPULATION"]].assign(date=date)
    frames.append(d)
pop = pd.concat(frames).drop_duplicates(["date", "COMMUNE", "LOCALITE"])
pop["POPULATION"] = pd.to_numeric(pop.POPULATION, errors="coerce")
pop["LOC"] = pop.LOCALITE.map(norm)
pop.to_csv(PROC / "population_localite.csv", index=False)
print(f"population : {pop.date.nunique()} dates, {pop.date.min()} → {pop.date.max()}")

# --- 2. Véhicules par localité -----------------------------------------------------------
frames = []
for f in sorted((RAW / "types-de-vehicules-par-localite").glob("*.xlsx")):
    y, mth = re.search(r"(\d{4})_(\d{2})", f.name).groups()
    d = pd.read_excel(f, engine="openpyxl")
    d.columns = [c.strip().upper() for c in d.columns]
    frames.append(d.assign(date=f"{y}-{mth}-01"))
veh = pd.concat(frames)
for c in ["TOTAL", "PERSONNE_PHYSIQUE", "PERSONNE_MORALE"]:
    veh[c] = pd.to_numeric(veh[c], errors="coerce").fillna(0)
veh["LOC"] = veh.LOCALITE.map(norm)
veh.to_csv(PROC / "vehicules_localite.csv", index=False)

# --- 3. Voitures par commune, rapportées à la population à la date la plus proche ----------
loc2com = (pop.sort_values("date").drop_duplicates("LOC", keep="last").set_index("LOC").COMMUNE)
cars = veh[veh.GROUPE_CATEGORIE.str.strip() == "VOITURE"].copy()
cars["COMMUNE"] = cars.LOC.map(loc2com)
unmatched = cars[cars.COMMUNE.isna()].groupby("LOC").TOTAL.sum().sort_values(ascending=False)
print(f"voitures non rattachées à une commune : {int(unmatched.sum())} "
      f"({unmatched.sum() / cars.TOTAL.sum():.1%}) – ex. {list(unmatched.index[:5])}")
cars = cars.groupby(["date", "COMMUNE"])[["TOTAL", "PERSONNE_PHYSIQUE", "PERSONNE_MORALE"]].sum().reset_index()

pop["COMMUNE"] = pop.LOC.map(loc2com)   # découpage communal le plus récent (fusions de communes)
pop_com = pop.groupby(["date", "COMMUNE"]).POPULATION.sum().reset_index()
pop_com["d"] = pd.to_datetime(pop_com.date)
cars["d"] = pd.to_datetime(cars.date)
cars = pd.merge_asof(cars.sort_values("d"), pop_com.sort_values("d")[["d", "COMMUNE", "POPULATION"]],
                     on="d", by="COMMUNE", direction="nearest")
cars["voitures_pour_1000_hab"] = 1000 * cars.TOTAL / cars.POPULATION
cars["voitures_privees_pour_1000_hab"] = 1000 * cars.PERSONNE_PHYSIQUE / cars.POPULATION
cars.drop(columns="d").to_csv(PROC / "voitures_commune.csv", index=False)
print(f"voitures_commune : {cars.date.nunique()} dates × {cars.COMMUNE.nunique()} communes")

# --- 4. Stationnement par commune (extrait national, produit par 06_parking_national.py) --
nat = PROC / "stationnement_surfaces_national.csv"
if nat.exists():
    s = pd.read_csv(nat)
    s["K"] = s.Kommune.map(norm_commune)
    com = pd.Series(pop.COMMUNE.unique())
    s["COMMUNE"] = s.K.map(dict(zip(com.map(norm_commune), com)))
    print("communes MMTP non appariées :", s[s.COMMUNE.isna()].Kommune.tolist())
    last = pd.read_csv(PROC / "voitures_commune.csv")
    last = last[last.date == "2022-01-01"]          # inventaire MMTP = 1er semestre 2022
    s = s.drop(columns="K").merge(last[["COMMUNE", "TOTAL", "POPULATION"]], on="COMMUNE", how="left")
    s["m2_stationnement_par_voiture"] = s.stationnement_voitures_m2 / s.TOTAL
    s["m2_stationnement_par_habitant"] = s.stationnement_voitures_m2 / s.POPULATION
    s.to_csv(PROC / "stationnement_commune.csv", index=False)
    print(f"stationnement_commune : {s.m2_stationnement_par_voiture.notna().sum()} communes")
