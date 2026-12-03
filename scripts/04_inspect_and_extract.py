"""Inspecte les fichiers téléchargés et extrait la zone de Mersch du GeoPackage MMTP.

Sorties (légères, versionnées dans le dépôt) :
    data/inspect/*.txt                         – aperçu de chaque fichier (colonnes, types, 15 premières lignes)
    data/processed/mersch_transport_landuse.gpkg – surfaces transport de la commune (champ Kommune = 'Mersch')
    data/inspect/landuse_mersch_summary.txt    – surfaces (m²) par catégorie pour chaque colonne textuelle
"""
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, INS = ROOT / "data/raw", ROOT / "data/processed", ROOT / "data/inspect"
INS.mkdir(parents=True, exist_ok=True)
pd.set_option("display.width", 250, "display.max_columns", 60, "display.max_colwidth", 40)


def describe(df: pd.DataFrame, title: str) -> str:
    out = [f"# {title}", f"shape: {df.shape}", "", "dtypes:", df.dtypes.to_string(), "",
           "head(15):", df.head(15).to_string()]
    for c in df.columns:
        if df[c].dtype == object and df[c].nunique() < 60:
            out += ["", f"valeurs de '{c}' ({df[c].nunique()}):", df[c].value_counts().head(60).to_string()]
    return "\n".join(out)


# 1. Fichiers tabulaires
for f in sorted(RAW.rglob("*")):
    if f.is_dir() or f.suffix.lower() not in {".csv", ".xlsx", ".xls", ".ods", ".json"} or "pr_cfl" in f.parts:
        continue
    if f.name == "manifest.json":
        continue
    tag = f"{f.parent.name}__{f.stem}"[:150]
    try:
        if f.suffix.lower() == ".csv":
            # séparateur et encodage inconnus → on laisse pandas deviner
            for enc in ("utf-8", "latin-1"):
                try:
                    df = pd.read_csv(f, sep=None, engine="python", encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
            (INS / f"{tag}.txt").write_text(describe(df, f.name))
        elif f.suffix.lower() in {".xlsx", ".xls", ".ods"}:
            sheets = pd.read_excel(f, sheet_name=None, header=None)
            txt = [f"feuilles: {list(sheets)}"]
            for name, df in list(sheets.items())[:6]:
                txt.append(describe(df, f"{f.name} / {name}"))
            (INS / f"{tag}.txt").write_text("\n\n".join(txt))
        else:
            (INS / f"{tag}.txt").write_text(f.read_text()[:5000])
        print("✓", f.relative_to(RAW))
    except Exception as e:
        print("✗", f.name, e)

# 2. GeoPackage MMTP : extrait de la commune de Mersch
# On filtre sur le champ « Kommune » de l'inventaire lui-même (pas de limite communale externe).
for gpkg in RAW.rglob("*.gpkg"):
    layers = pyogrio.list_layers(gpkg)
    lines = [f"# {gpkg.name}", f"couches: {layers.tolist()}"]
    parts = []
    for layer, _geomtype in layers:
        info = pyogrio.read_info(gpkg, layer=layer)
        lines += ["", f"## {layer}  crs={info['crs']}  n={info['features']}  champs={list(info['fields'])}"]
        if "Kommune" not in info["fields"]:
            continue
        gdf = gpd.read_file(gpkg, layer=layer, where="Kommune = 'Mersch'")
        if gdf.empty:
            continue
        gdf["layer"] = layer
        gdf["area_m2"] = gdf.to_crs(2169).area
        gdf["length_m"] = gdf.to_crs(2169).length
        lines.append(gdf.drop(columns="geometry").head(10).to_string())
        for c in gdf.columns:
            if gdf[c].dtype == object and c != "layer" and 1 < gdf[c].nunique() < 80:
                lines += ["", f"surface (m²) et nombre d'objets par '{c}':",
                          gdf.groupby(c)["area_m2"].agg(["count", "sum"]).sort_values("sum", ascending=False)
                          .round(0).to_string()]
        parts.append(gdf)
    if parts:
        pd.concat(parts).pipe(gpd.GeoDataFrame).to_file(PROC / "mersch_transport_landuse.gpkg", driver="GPKG")
    (INS / "landuse_mersch_summary.txt").write_text("\n".join(lines))
    print("✓ GeoPackage : extrait de la commune de Mersch")
