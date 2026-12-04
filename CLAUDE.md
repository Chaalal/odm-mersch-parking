# Contexte du projet — à lire avant toute action

## La mission
Test technique pour un poste de data scientist au **Ministère de la Mobilité et des Travaux publics (MMTP), Luxembourg**.
Remise le **lundi 7 décembre 2026 à 9h**, puis présentation orale de 30 min.

La commune de Mersch dit : « la situation du stationnement est intenable, les gens ne trouvent pas de place ».
Il faut aider un **conseiller senior du ministère** à préparer sa réponse, avec **uniquement des données ouvertes**.
Le jury évalue surtout le **cadrage**, la **clarté** et l'**honnêteté sur les limites**, pas la sophistication technique.

## Comment travailler avec moi (important)
- **Réponds en français.**
- **Reste simple.** Pas de sur-ingénierie : pas de classes, d'abstractions, de configuration ou de gestion d'erreurs
  inutiles. Du pandas lisible, des fonctions courtes seulement si elles servent plusieurs fois.
- **Écris du code comme un humain** : noms de variables clairs en français ou en anglais simple, commentaires courts
  qui expliquent le *pourquoi*, pas de commentaires évidents, pas de docstrings à rallonge.
- **Ne réécris pas** un script ou le notebook en entier pour un petit changement : modifie juste ce qu'il faut.
- **Explique-moi ce que tu fais** en quelques phrases simples : je dois pouvoir défendre chaque ligne à l'oral.
- **Vérifie les chiffres** en exécutant le code plutôt que de les estimer. Si un résultat change une conclusion, dis-le.
- Demande-moi avant de supprimer des fichiers ou de changer la structure du projet.

## Règles Git (à respecter absolument)
- Une **collecte automatique** tourne sur GitHub Actions et **commit toutes les 10 minutes** dans `data/raw/pr_cfl/`.
- Donc : **toujours `git pull --rebase` avant de commit/push**, sinon le push sera refusé.
- **Ne jamais modifier** `data/raw/pr_cfl/` ni lancer `scripts/02_collect_pr_occupancy.py` en local.
- **Ne pas toucher** aux fichiers `.github/workflows/` sans me demander : ils font tourner la collecte.
- Les scripts régénèrent `data/processed/` : s'il y a des modifications locales qui bloquent un pull, on peut les annuler
  (`git checkout -- data/processed`), elles sont recalculables.

## Organisation du projet
```
scripts/01_download_datapublic.py   télécharge les jeux data.public.lu (--big pour le GeoPackage de 312 Mo)
scripts/02_collect_pr_occupancy.py  un relevé de l'API P+R des CFL (tourne sur GitHub, PAS en local)
scripts/04_inspect_and_extract.py   aperçus des fichiers (data/inspect) + extrait MMTP de Mersch
scripts/06_parking_national.py      surfaces de stationnement par commune (inventaire MMTP 2022)
scripts/05_build_tables.py          tables propres : population, véhicules, voitures/commune, stationnement/commune
notebooks/analyse_mersch.py         LA source du notebook (format jupytext) → modifier celui-ci
notebooks/analyse_mersch.ipynb      version exécutée, régénérée par le workflow render-notebook
output/analyse_mersch.html          version sans code pour le conseiller
data/raw → data/inspect → data/processed   (brut jamais modifié → aperçus → tables propres)
```
Ordre local : `01 --big` → `04` → `06` → `05` → notebook.
Pour régénérer le notebook et le HTML : workflow GitHub **render-notebook** (onglet Actions → Run workflow),
ou en local : `jupytext --to ipynb notebooks/analyse_mersch.py` puis exécuter le notebook.

## La démarche : 3 hypothèses
- **A — Les habitants ont trop de voitures** → données RNPP (population) + SNCA (véhicules). **Non soutenue.**
- **B — L'offre publique est trop faible** → inventaire MMTP 2022 des surfaces de transport. **Non soutenue.**
- **C — Des usagers extérieurs occupent les places** (navetteurs, visiteurs) → API P+R des CFL relevée par nous.
  **Précisée** : le P+R n'est jamais saturé ; la tension, si elle existe, est probablement au centre, pour des visites courtes.

## Résultats clés (vérifiés)
- **Voitures de particuliers** : 553 pour 1 000 hab. à Mersch (juin 2023), **78e sur 101** communes,
  **médiane des communes 619**. Population +11,5 % (2019→2026), comme le pays (+11,2 %).
- **Stationnement public** : 50 962 m² pour voitures (756 surfaces) = **7,9 m² par voiture**, **14e sur 100**,
  médiane 5,3 m². 63 % de cette surface est à moins d'1 km de la gare.
- **P+R de la gare (405 places, dont 11 PMR et 10 recharge)** : remplissage 6h-9h, **pic 85-86 % vers midi**,
  même profil chaque jour de semaine, **jamais moins de 46 places ordinaires libres**.
  Moyenne sur 24 h (mercredi) 37,9 %, contre **37,7 % en 2023-24** (réponse à la question parlementaire n° 332) :
  usage inchangé. Au pic, occupation des places ordinaires ≈ 88 % (les places PMR restent vides).
- Le P+R est à ~10 min à pied du centre (place Saint-Michel) ; sa gratuité est réservée aux usagers du train
  venant de plus de 1,5 km.

## Pièges de données déjà identifiés (ne pas les réintroduire)
1. **`Shape_Area` / `Shape_Length` du GeoPackage MMTP sont faux** (×2,39 et ×1,55, calculés en Web Mercator).
   Toujours calculer les surfaces depuis la géométrie en **EPSG:2169**.
2. **Comparer à la médiane des communes**, pas au ratio national (tiré vers le bas par Luxembourg-Ville).
3. **Utiliser les voitures de particuliers** (`PERSONNE_PHYSIQUE`) : les voitures de société sont immatriculées
   au siège de l'entreprise (82 % du parc à Leudelange).
4. Sélectionner Mersch avec le champ **`Kommune` de l'inventaire MMTP**, pas une limite OpenStreetMap (écartée).
5. Fichiers RNPP hétérogènes (Excel sans extension, encodages, fusions de communes) : tout passe par `05_build_tables.py`.
6. L'API CFL ne fournit l'occupation que pour **3 P+R sur 8** (Mersch, Belval, Rodange).

## Travail restant (par priorité)
1. **Mettre à jour le notebook** (`notebooks/analyse_mersch.py`) :
   - hypothèse A : passer de `voitures_pour_1000_hab` / moyenne nationale à
     `voitures_privees_pour_1000_hab` / **médiane des communes** (le texte actuel dit « moins que la moyenne nationale ») ;
   - ajouter le calcul des **places ordinaires libres** du P+R (depuis `data/raw/pr_cfl/snapshots.jsonl`,
     champs `currentTotalFreeSpaces`, `currentPMRFreeSpaces`, `currentECarFreeSpaces`) et la superposition des jours ;
   - ajouter le contexte trouvé (à citer prudemment, à revérifier) : zones de stationnement payant par couleur à Mersch
     depuis le 1er juin 2023 ; concept « Parkraummanagement » financé par la commune (≈ 167 000 € selon son bulletin
     de 2019) mais non publié = donnée clé à demander ; stratégie nationale **parken.lu** : objectif d'occupation de
     **85 %** pour les places à rotation (le P+R est donc pile à la cible) ; il existe un **P&R communal Lohr**
     (~248 places) absent des données CFL ;
   - section « Avec plus de temps » : proposer l'**analyse d'accessibilité** (places atteignables à 3 et 5 min de marche
     de chaque destination : gare, mairie, commerces, écoles ; réseau piéton OSM, isochrones, inventaire MMTP pour l'offre).
     C'est une **perspective**, pas un calcul réalisé.
2. Relancer le rendu (workflow render-notebook) le **dimanche 6 décembre** pour intégrer toute la semaine de relevés.
3. Après la remise : désactiver le workflow `collect-pr-occupancy`.

## Livrables existants
- Notebook + HTML (ci-dessus).
- Une présentation PowerPoint de 18 diapositives (hors dépôt, sur mon ordinateur) qui contient déjà les chiffres corrigés.
