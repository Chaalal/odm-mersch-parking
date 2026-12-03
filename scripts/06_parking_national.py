"""Surfaces de stationnement par commune, pour tout le pays (inventaire MMTP 2022).

Les surfaces sont calculées à partir des géométries en LUREF (EPSG:2169).
ATTENTION : ne pas utiliser les champs Shape_Area / Shape_Length du fichier. Ils ont manifestement été calculés
en Web Mercator : ils surestiment toutes les surfaces d'un facteur ≈ 2,39 (= 1/cos²(latitude)) et les longueurs
d'un facteur ≈ 1,55, de façon constante (vérifié sur les 4 553 surfaces de Mersch, écart-type du rapport 0,001).

Sortie : data/processed/stationnement_surfaces_national.csv
"""
from pathlib import Path

import pyogrio

ROOT = Path(__file__).resolve().parents[1]
gpkg = next((ROOT / "data/raw/utilisation-du-sol-pour-les-transports-2022").glob("*.gpkg"))
layer = next(l for l, _ in pyogrio.list_layers(gpkg) if l.startswith("Vehrkers"))

df = pyogrio.read_dataframe(gpkg, layer=layer,
                            columns=["Kommune", "Nutzung", "Park_Bauar", "Park_Nutzu", "Ebene", "Shape_Area"])
df["area_m2"] = df.geometry.to_crs(2169).area
ratio = (df.Shape_Area / df.area_m2).describe()
print("contrôle Shape_Area / surface réelle :", ratio[["mean", "std", "min", "max"]].round(3).to_dict())
df["Shape_Area"] = df["area_m2"]          # toutes les agrégations ci-dessous utilisent la surface réelle
df = df.drop(columns="geometry")
df["Park_Bauar"] = df.Park_Bauar.fillna("").str.strip()
df["Park_Nutzu"] = df.Park_Nutzu.fillna("").str.strip()

park = df[df.Nutzung == "Park-/Abstellflaeche"]
car = park[park.Park_Nutzu.str.startswith("MIV")]          # MIV = transport individuel motorisé (voitures)
out = (df.groupby("Kommune").Shape_Area.sum().rename("surface_transport_m2").to_frame()
       .join(df[df.Nutzung == "Strasse"].groupby("Kommune").Shape_Area.sum().rename("surface_chaussee_m2"))
       .join(car.groupby("Kommune").Shape_Area.sum().rename("stationnement_voitures_m2"))
       .join(car.groupby("Kommune").size().rename("nb_surfaces_stationnement"))
       .join(car[car.Ebene.astype(str) != "0"].groupby("Kommune").Shape_Area.sum().rename("stationnement_hors_sol_m2"))
       .fillna(0).round(0).reset_index())
out.to_csv(ROOT / "data/processed/stationnement_surfaces_national.csv", index=False)
print(out.sort_values("stationnement_voitures_m2", ascending=False).head(15).to_string())
print("\nNutzung (pays) :\n", df.groupby("Nutzung").Shape_Area.sum().sort_values(ascending=False).round(0).to_string())
print("\nPark_Nutzu (pays) :\n", park.groupby("Park_Nutzu").Shape_Area.agg(["count", "sum"]).round(0).to_string())

# --- Géométries de Mersch pour la carte du notebook (WGS84, GeoJSON léger) ----------------
import geopandas as gpd  # noqa: E402

g = gpd.read_file(gpkg, layer=layer, where="Kommune = 'Mersch'",
                  columns=["Nutzung", "Park_Bauar", "Park_Nutzu", "Ebene", "Shape_Area"])
g = g[g.Nutzung.isin(["Strasse", "Park-/Abstellflaeche"])]
g["geometry"] = g.geometry.simplify(0.5)      # 0,5 m : suffisant pour une carte, fichier ~5× plus léger
g.to_crs(4326).to_file(ROOT / "data/processed/mersch_voirie_stationnement.geojson", driver="GeoJSON")
print(f"Mersch : {len(g)} surfaces exportées pour la carte")
