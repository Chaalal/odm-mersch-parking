"""Limite communale de Mersch + offre de stationnement cartographiée dans OpenStreetMap.

OSM est sous licence ODbL (réutilisation libre avec attribution « © contributeurs OpenStreetMap »).
Attention : la complétude des tags `capacity` est variable → à documenter comme limite.

Sorties :
    data/processed/mersch_commune.gpkg
    data/processed/mersch_parkings_osm.gpkg
"""
from pathlib import Path

import osmnx as ox
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

# 1. Limite de la commune (admin_level 8 au Luxembourg)
commune = ox.geocode_to_gdf("Mersch, Canton Mersch, Luxembourg")
commune.to_file(OUT / "mersch_commune.gpkg", driver="GPKG")
poly = commune.geometry.iloc[0]
print("Commune :", commune["display_name"].iloc[0])

# 2. Parkings : surfaces, parkings souterrains/silos, places isolées
tags = {"amenity": ["parking", "parking_space"], "parking": True}
pk = ox.features_from_polygon(poly, tags)
keep = [c for c in ["amenity", "parking", "name", "capacity", "access", "fee",
                    "operator", "park_ride", "maxstay", "geometry"] if c in pk.columns]
pk = pk[keep].reset_index()
pk["capacity_num"] = pd.to_numeric(pk.get("capacity"), errors="coerce")
# surface en m² (projection LUREF EPSG:2169) – utile pour estimer la capacité quand le tag manque
pk["area_m2"] = pk.to_crs(2169).area
pk.to_file(OUT / "mersch_parkings_osm.gpkg", driver="GPKG")

parkings = pk[pk["amenity"] == "parking"]
print(f"{len(parkings)} parkings OSM, dont {parkings['capacity_num'].notna().sum()} avec capacité "
      f"renseignée (total déclaré : {int(parkings['capacity_num'].sum())} places)")
