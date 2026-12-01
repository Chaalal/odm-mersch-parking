"""Télécharge les jeux de données data.public.lu utiles via l'API udata.

Usage :
    python scripts/01_download_datapublic.py            # tout sauf les gros fichiers (> 50 Mo)
    python scripts/01_download_datapublic.py --big      # inclut le GeoPackage (~312 Mo)

Chaque jeu est rangé dans data/raw/<slug>/ avec un manifest.json (URL, date, licence)
pour la traçabilité / reproductibilité.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

API = "https://data.public.lu/api/1/datasets/{slug}/"
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

DATASETS = {
    # proposés dans l'énoncé
    "utilisation-du-sol-pour-les-transports-2022": "Surfaces dédiées au transport (MMTP, GeoPackage)",
    "types-de-vehicules-par-localite": "Véhicules immatriculés par localité (SNCA)",
    "categories-de-permis-de-conduire-par-age-et-sexe-2018-2025": "Permis de conduire (SNCA)",
    "registre-national-des-personnes-physiques-rnpp-pyramide-dage-par-commune-population-age-pyramid-per-municipality": "Pyramide des âges par commune (RNPP)",
    "registre-national-des-personnes-physiques-rnpp-population-par-localite-population-per-locality": "Population par localité (RNPP)",
    # ajout : P+R CFL (liste + API temps réel ; pas de fichier, seulement des liens)
    "liste-des-p-r-cfl": "P+R CFL – capacité et occupation temps réel",
}

WANTED = {"csv", "xlsx", "xls", "json", "geojson", "gpkg", "zip", "ods"}
MAX_MB_DEFAULT = 50


def fetch(slug: str, allow_big: bool) -> None:
    meta = requests.get(API.format(slug=slug), timeout=60)
    meta.raise_for_status()
    ds = meta.json()
    out = RAW / slug
    out.mkdir(parents=True, exist_ok=True)

    manifest = {
        "title": ds.get("title"),
        "license": ds.get("license"),
        "organization": (ds.get("organization") or {}).get("name"),
        "page": ds.get("page"),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "resources": [],
    }
    for r in ds.get("resources", []):
        fmt = (r.get("format") or "").lower()
        size_mb = (r.get("filesize") or 0) / 1e6
        entry = {"title": r.get("title"), "format": fmt, "url": r.get("url"),
                 "size_mb": round(size_mb, 1), "downloaded": False}
        if fmt in WANTED and (allow_big or size_mb <= MAX_MB_DEFAULT):
            name = r.get("title") or Path(r["url"]).name
            if not Path(name).suffix:
                name = f"{name}.{fmt}"
            dest = out / name.replace("/", "_")
            if not dest.exists():
                print(f"  ↓ {dest.name} ({size_mb:.1f} Mo)")
                with requests.get(r["url"], stream=True, timeout=300) as resp:
                    resp.raise_for_status()
                    with open(dest, "wb") as f:
                        for chunk in resp.iter_content(1 << 20):
                            f.write(chunk)
            entry["downloaded"] = True
            entry["local_file"] = dest.name
        manifest["resources"].append(entry)

    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    n = sum(e["downloaded"] for e in manifest["resources"])
    print(f"✓ {slug}: {n}/{len(manifest['resources'])} ressources téléchargées "
          f"(licence : {manifest['license']})")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--big", action="store_true", help="inclure les fichiers > 50 Mo")
    p.add_argument("--only", nargs="*", help="limiter à certains slugs")
    args = p.parse_args()

    for slug, label in DATASETS.items():
        if args.only and slug not in args.only:
            continue
        print(f"\n— {label}")
        try:
            fetch(slug, args.big)
        except Exception as e:  # on continue même si un jeu échoue
            print(f"✗ {slug}: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
