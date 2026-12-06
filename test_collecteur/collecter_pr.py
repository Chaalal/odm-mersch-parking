import csv
import json
import os
import time
from datetime import datetime, timezone
from urllib.request import urlopen

# Relève l'occupation des P+R CFL toutes les 10 minutes (API open data, data.public.lu).
# L'API ne donne que l'instant présent : il faut la laisser tourner pour avoir un historique.
# Lancer avec : python collecter_pr.py   (Ctrl + C pour arrêter)

API = "https://pr-mobile-a.cfl.lu/OpenData/ParkAndRide/"
FICHIER = "data/raw/pr_occupation.csv"
COLONNES = ["timestamp_utc", "id", "name", "totalCapacity",
            "currentTotalOccupancy", "currentPMROccupancy", "currentECarOccupancy"]


def lire(url):
    with urlopen(url, timeout=30) as reponse:
        return json.load(reponse)


nouveau_fichier = not os.path.exists(FICHIER)
while True:
    heure = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        with open(FICHIER, "a", newline="", encoding="utf-8") as f:
            ecrivain = csv.DictWriter(f, fieldnames=COLONNES, extrasaction="ignore")
            if nouveau_fichier:
                ecrivain.writeheader()
                nouveau_fichier = False
            for parking in lire(API):
                try:
                    details = lire(API + parking["id"])
                except Exception:
                    details = {}  # P+R sans comptage : on garde seulement son nom et sa capacité
                ecrivain.writerow({**parking, **details, "timestamp_utc": heure})
        print(heure, "relevé enregistré", flush=True)
    except Exception as erreur:  # une coupure réseau ne doit pas arrêter la collecte
        print(heure, "erreur :", erreur, flush=True)
    time.sleep(600)
