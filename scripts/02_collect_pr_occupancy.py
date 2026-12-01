"""Collecte l'occupation des P+R CFL (API open data temps réel).

L'API ne fournit QUE l'instant présent : pour avoir une série temporelle il faut
l'interroger régulièrement. À lancer le plus tôt possible (idéalement toutes les
10 min jusqu'à la remise) → profil semaine / week-end, heures de pointe.

Usage :
    python scripts/02_collect_pr_occupancy.py              # un relevé (pour cron / GitHub Actions)
    python scripts/02_collect_pr_occupancy.py --loop 600   # relevé toutes les 600 s

Sorties :
    data/raw/pr_cfl/snapshots.jsonl   – réponses brutes (une ligne par P+R et par relevé)
    data/raw/pr_cfl/occupancy.csv     – table aplatie : timestamp, id, name, capacité, occupation
"""
import argparse
import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE = "https://pr-mobile-a.cfl.lu/OpenData/ParkAndRide/"
OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "pr_cfl"
FIELDS = ["timestamp_utc", "id", "name", "totalCapacity",
          "currentTotalOccupancy", "currentPMROccupancy", "currentECarOccupancy"]


def pick(d: dict, key: str):
    """Cherche une clé sans tenir compte de la casse, y compris un niveau plus bas."""
    for k, v in d.items():
        if k.lower() == key.lower():
            return v
    for v in d.values():
        if isinstance(v, dict):
            found = pick(v, key)
            if found is not None:
                return found
    return None


def snapshot() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    sites = requests.get(BASE, timeout=30).json()
    if isinstance(sites, dict):  # au cas où la liste serait enveloppée
        sites = next((v for v in sites.values() if isinstance(v, list)), [])

    csv_path = OUT / "occupancy.csv"
    new_file = not csv_path.exists()
    with open(OUT / "snapshots.jsonl", "a") as raw, open(csv_path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for s in sites:
            sid = pick(s, "id")
            try:
                det = requests.get(f"{BASE}{sid}", timeout=30).json()
            except Exception as e:
                det = {"error": str(e)}
            raw.write(json.dumps({"timestamp_utc": ts, "list": s, "details": det},
                                 ensure_ascii=False) + "\n")
            w.writerow({
                "timestamp_utc": ts,
                "id": sid,
                "name": pick(s, "name"),
                "totalCapacity": pick(det, "totalCapacity") or pick(s, "totalCapacity"),
                "currentTotalOccupancy": pick(det, "currentTotalOccupancy"),
                "currentPMROccupancy": pick(det, "currentPMROccupancy"),
                "currentECarOccupancy": pick(det, "currentECarOccupancy"),
            })
    print(f"{ts} – {len(sites)} P+R relevés")
    return len(sites)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--loop", type=int, default=0, help="intervalle en secondes (0 = un seul relevé)")
    args = p.parse_args()
    while True:
        try:
            snapshot()
        except Exception as e:
            print(f"erreur : {e}")
        if not args.loop:
            break
        time.sleep(args.loop)


if __name__ == "__main__":
    main()
