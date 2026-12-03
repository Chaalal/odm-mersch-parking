# ---
# jupyter:
#   jupytext:
#     formats: py:percent,ipynb
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Stationnement à Mersch : « la situation est intenable » ?
#
# **Pour :** conseiller senior, MMTP — préparation de la réponse à la commune de Mersch.
# **Données :** uniquement des données ouvertes (data.public.lu, API open data CFL). Code et données : dépôt GitHub.
#
# ---
#
# ## En bref
#
# *(Les chiffres ci-dessous sont recalculés à chaque exécution du notebook.)*

# %% tags=["remove-input"]
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
PROC, OUT = ROOT / "data/processed", ROOT / "output"
OUT.mkdir(exist_ok=True)

try:  # rendu Markdown dans Jupyter, texte brut sinon
    from IPython.display import Markdown, display

    def md(text):
        display(Markdown(text))
except ImportError:
    def md(text):
        print(text)

# Style des graphiques : Mersch en bleu, le reste en gris, encre de texte neutre, axes discrets
BLUE, ORANGE, AQUA, GREY, LIGHT = "#257de0", "#f47230", "#00b894", "#9e9e9e", "#d9d9d9"
INK, INK2 = "#191919", "#666666"
plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 150, "font.size": 10, "axes.edgecolor": LIGHT,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#eeeeee", "grid.linewidth": 0.8, "axes.axisbelow": True,
    "axes.titlelocation": "left", "axes.titlesize": 11, "axes.titleweight": "bold",
})

JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]


def fr(x, d=0):
    """Nombre au format français : espace fine pour les milliers, virgule décimale."""
    return f"{x:,.{d}f}".replace(",", "\u202f").replace(".", ",")


PEERS = ["Mersch", "Ettelbruck", "Diekirch", "Lintgen", "Lorentzweiler", "Junglinster",
         "Colmar-Berg", "Bissen", "Helperknapp", "Steinsel"]

pop = pd.read_csv(PROC / "population_localite.csv")
cars = pd.read_csv(PROC / "voitures_commune.csv")
park = pd.read_csv(PROC / "stationnement_commune.csv")
pr = pd.read_csv(ROOT / "data/raw/pr_cfl/occupancy.csv")

# --- indicateurs utilisés dans le texte ---
pc = pop.groupby(["date", "COMMUNE"]).POPULATION.sum().unstack()
d0, d1 = pc.index.min(), pc.index.max()
g_mersch = pc.loc[d1, "Mersch"] / pc.loc[d0, "Mersch"] - 1
g_pays = pc.loc[d1].sum() / pc.loc[d0].sum() - 1

last = cars.date.max()
c_last = cars[cars.date == last]
mot_mersch = c_last.loc[c_last.COMMUNE == "Mersch", "voitures_pour_1000_hab"].item()
mot_pays = 1000 * c_last.TOTAL.sum() / c_last.POPULATION.sum()
cm = cars[cars.COMMUNE == "Mersch"].set_index("date")
g_cars = cm.TOTAL.iloc[-1] / cm.TOTAL.iloc[0] - 1

pk = park.dropna(subset=["m2_stationnement_par_voiture"]).copy()
pk["rang"] = pk.m2_stationnement_par_voiture.rank(ascending=False).astype(int)
pk_m = pk[pk.COMMUNE == "Mersch"].iloc[0]
med = pk.m2_stationnement_par_voiture.median()

pr["t"] = pd.to_datetime(pr.timestamp_utc, utc=True).dt.tz_convert("Europe/Luxembourg")
prm = pr[pr.name.str.strip() == "Mersch"].dropna(subset=["currentTotalOccupancy"]).copy()
prm["occ"] = 100 * prm.currentTotalOccupancy
prm["semaine"] = prm.t.dt.dayofweek < 5
n_jours = prm[prm.semaine].t.dt.date.nunique()
provisoire = n_jours < 5
occ_moy_sem = prm.loc[prm.semaine, "occ"].mean()
pic = prm.loc[prm.occ.idxmax()]

md(f"""
- **La pression ne vient pas d'une explosion du nombre de voitures des habitants.** Mersch compte
  **{mot_mersch:.0f} voitures pour 1 000 habitants** ({last[:7]}), **moins que la moyenne nationale ({mot_pays:.0f})**.
  La population a crû de **+{fr(100*g_mersch, 1)} %** entre {d0[:7]} et {d1[:7]}, au rythme du pays (+{fr(100*g_pays, 1)} %) ;
  le parc de voitures de la commune de **+{fr(100*g_cars, 1)} %** entre {cm.index[0][:7]} et {cm.index[-1][:7]}.
- **L'offre publique de stationnement est plutôt généreuse.** L'inventaire MMTP 2022 recense
  **{fr(pk_m.stationnement_voitures_m2)} m²** de surfaces de stationnement pour voitures à Mersch, soit
  **{fr(pk_m.m2_stationnement_par_voiture, 1)} m² par voiture immatriculée** — **{pk_m.rang}ᵉ sur {len(pk)} communes**
  (médiane nationale : {fr(med, 1)} m²), *avant même* l'ouverture du P+R de 405 places en 2023.
- **Le P+R de la gare (405 places)** : sur {n_jours} jour(s) de semaine relevés toutes les 10 min, occupation moyenne
  **{occ_moy_sem:.0f} %**, pic **{pic.occ:.0f} %** ({JOURS[pic.t.dayofweek]} {pic.t:%d/%m %Hh%M}){" — *chiffres provisoires, collecte en cours*" if provisoire else ""}.
  Référence : **37,67 %** d'occupation journalière moyenne en semaine entre juin 2023 et février 2024
  (réponse ministérielle à la question parlementaire n° 332, mars 2024).
- **Conclusion provisoire :** les données ne montrent pas de pénurie structurelle de places *pour les habitants*.
  Si les gens « ne trouvent pas de place », l'explication la plus plausible est **une concurrence entre usages**
  (navetteurs du train, visiteurs d'un pôle régional, résidents) **à certains endroits et à certaines heures** —
  un problème de **gestion** du stationnement plutôt que de **capacité**. Ce que les données ouvertes ne permettent
  pas de mesurer : l'occupation réelle des rues. C'est la première chose à demander à la commune.
""")

# %% [markdown]
# ## 1. Reformuler la question
#
# « Les gens ne trouvent pas de place » peut recouvrir trois problèmes différents, qui n'appellent pas la même réponse :
#
# | Si le problème est… | …on devrait observer | Réponse publique typique |
# |---|---|---|
# | **A. Les habitants ont trop de voitures pour l'espace disponible** | motorisation élevée ou en forte hausse, peu de surface de stationnement | normes de stationnement dans les PAP, garages résidentiels |
# | **B. L'offre publique est faible par rapport aux communes comparables** | peu de m² de stationnement par voiture | création de places (coûteux, consomme du sol) |
# | **C. Des usagers extérieurs occupent les places** (navetteurs, visiteurs) | demande forte autour de la gare et du centre, P+R saturé | gestion : durée limitée, vignettes résidentielles, tarification, report vers le P+R / le bus |
#
# Le ministère a intérêt à savoir lequel c'est, car il ne finance et n'outille pas les mêmes choses dans chaque cas.
# La suite teste A, B et C avec les données ouvertes disponibles.
#
# **Communes de comparaison :** les deux autres pôles régionaux du nord de la ligne 10 (Ettelbruck, Diekirch)
# et les communes voisines ou de taille proche (Lintgen, Lorentzweiler, Junglinster, Colmar-Berg, Bissen,
# Helperknapp, Steinsel). Les chiffres nationaux portent sur toutes les communes.

# %% [markdown]
# ## 2. Hypothèse A — la demande des habitants
#
# *Sources : RNPP (population par localité, trimestriel 2019–2026) ; SNCA (véhicules immatriculés par localité,
# 6 photographies 2017–2023). Les localités sont rattachées à leur commune actuelle (fusions comprises).*

# %% tags=["remove-input"]
fig, axes = plt.subplots(1, 2, figsize=(11, 4))

ax = axes[0]
for com, g in cars[cars.COMMUNE.isin(PEERS)].groupby("COMMUNE"):
    if com != "Mersch":
        ax.plot(pd.to_datetime(g.date), g.voitures_pour_1000_hab, color=LIGHT, lw=1.2)
nat = cars.groupby("date").apply(lambda g: 1000 * g.TOTAL.sum() / g.POPULATION.sum())
ax.plot(pd.to_datetime(nat.index), nat.values, color=GREY, lw=2, ls="--")
ax.plot(pd.to_datetime(cm.index), cm.voitures_pour_1000_hab, color=BLUE, lw=2.5, marker="o", ms=4)
ax.annotate("Mersch", (pd.to_datetime(cm.index[-1]), cm.voitures_pour_1000_hab.iloc[-1]),
            xytext=(6, 0), textcoords="offset points", color=INK, va="center", fontweight="bold")
ax.annotate("Pays", (pd.to_datetime(nat.index[-1]), nat.iloc[-1]), xytext=(6, 0),
            textcoords="offset points", color=INK2, va="center")
ax.set_title("Voitures pour 1 000 habitants")
ax.set_ylabel("voitures / 1 000 hab.")
ax.text(0, -0.16, "Gris clair : communes de comparaison", transform=ax.transAxes, color=INK2, fontsize=8)

ax = axes[1]
idx = pc[PEERS].div(pc[PEERS].iloc[0]) * 100
x = pd.to_datetime(idx.index)
for com in PEERS[1:]:
    ax.plot(x, idx[com], color=LIGHT, lw=1.2)
ax.plot(x, pc.sum(axis=1) / pc.sum(axis=1).iloc[0] * 100, color=GREY, lw=2, ls="--")
ax.plot(x, idx["Mersch"], color=BLUE, lw=2.5)
ax.annotate("Mersch", (x[-1], idx["Mersch"].iloc[-1]), xytext=(6, 0), textcoords="offset points",
            fontweight="bold", va="center")
ax.annotate("Pays", (x[-1], pc.sum(axis=1).iloc[-1] / pc.sum(axis=1).iloc[0] * 100), xytext=(6, -8),
            textcoords="offset points", color=INK2, va="center")
ax.set_title(f"Population (base 100 = {d0[:7]})")
fig.tight_layout()
fig.savefig(OUT / "fig1_demande_habitants.png", bbox_inches="tight")
plt.show()

# %% tags=["remove-input"]
t = (cars[cars.date == last].set_index("COMMUNE").loc[PEERS,
     ["POPULATION", "TOTAL", "PERSONNE_MORALE", "voitures_pour_1000_hab"]]
     .rename(columns={"POPULATION": "habitants", "TOTAL": "voitures", "PERSONNE_MORALE": "dont sociétés",
                      "voitures_pour_1000_hab": "voitures / 1 000 hab."}).round(0).astype(int)
     .sort_values("voitures / 1 000 hab.", ascending=False))
md(f"**Voitures immatriculées, {last[:7]}** (pays : {mot_pays:.0f} voitures / 1 000 hab.)")
display(t) if "display" in globals() else print(t)

# %% [markdown]
# **Lecture :** Mersch est *sous* la moyenne nationale de motorisation et sa population progresse au rythme du pays.
# Rien n'indique une hausse soudaine de la demande des habitants qui expliquerait une situation devenue « intenable ».
# **→ L'hypothèse A n'est pas soutenue.**
#
# *Limites :* les données SNCA s'arrêtent en juin 2023 ; la population, elle, va jusqu'en septembre 2026. Les
# photographies SNCA de 2017 et 2018 sont rapportées à la population de début 2019 (premier point RNPP disponible),
# ce qui sous-estime un peu la motorisation de ces deux années. La bosse de 2020 (photographie d'octobre, en pleine
# crise sanitaire) se retrouve dans toutes les communes et au niveau national.
# Le chiffre « voitures de sociétés » est compté à l'adresse du détenteur, pas forcément de l'utilisateur.

# %% [markdown]
# ## 3. Hypothèse B — l'offre de stationnement public
#
# *Source : MMTP, « Utilisation du sol pour les transports », relevé du 1er semestre 2022 (CC0) — surfaces classées
# `Park-/Abstellflaeche` réservées aux voitures (`MIV`). On rapporte la surface au nombre de voitures immatriculées
# dans la commune en janvier 2022.*

# %% tags=["remove-input"]
p = pk[pk.COMMUNE.isin(PEERS)].sort_values("m2_stationnement_par_voiture")
fig, ax = plt.subplots(figsize=(8, 4.2))
cols = [BLUE if c == "Mersch" else LIGHT for c in p.COMMUNE]
ax.barh(p.COMMUNE, p.m2_stationnement_par_voiture, color=cols, height=0.6)
for y, (v, c) in enumerate(zip(p.m2_stationnement_par_voiture, p.COMMUNE)):
    ax.text(v + 0.3, y, fr(v, 1), va="center", fontsize=9, color=INK if c == "Mersch" else INK2,
            fontweight="bold" if c == "Mersch" else "normal")
ax.axvline(med, color=GREY, ls="--", lw=1.5)
ax.text(med + 0.2, -0.9, f"médiane des {len(pk)} communes : {fr(med, 1)}", color=INK2, fontsize=8.5, va="center")
ax.set_ylim(-1.3, len(p) - 0.5)
ax.set_title("Surface de stationnement public par voiture immatriculée (m², 2022)")
ax.grid(axis="y", visible=False)
fig.tight_layout()
fig.savefig(OUT / "fig2_offre_stationnement.png", bbox_inches="tight")
plt.show()

md(f"""Mersch dispose de **{fr(pk_m.stationnement_voitures_m2)} m²** de stationnement pour voitures
({pk_m.nb_surfaces_stationnement:.0f} surfaces), soit **{fr(pk_m.m2_stationnement_par_voiture, 1)} m² par voiture** :
**{pk_m.rang}ᵉ commune sur {len(pk)}**. Ordre de grandeur très approximatif : à raison de 15 à 25 m² par place
(place en bordure, ou parking avec allées), cela correspondrait à **{fr(pk_m.stationnement_voitures_m2/25)}
à {fr(pk_m.stationnement_voitures_m2/15)} places** publiques, pour {fr(pk_m.TOTAL)} voitures immatriculées — sans compter
les garages et emplacements privés, ni le P+R ouvert en 2023. *Ce chiffrage en places est une conversion, pas un
comptage : il sert à situer l'ordre de grandeur, pas à être cité tel quel.*
""")

# %% tags=["remove-input"]
geo = PROC / "mersch_voirie_stationnement.geojson"
try:
    import geopandas as gpd

    g = gpd.read_file(geo).to_crs(2169)
    gare = gpd.GeoSeries.from_xy([6.111], [49.751], crs=4326).to_crs(2169)
    fig, ax = plt.subplots(figsize=(8, 8))
    g[g.Nutzung == "Strasse"].plot(ax=ax, color=LIGHT, linewidth=0)
    pk_geo = g[(g.Nutzung == "Park-/Abstellflaeche") & g.Park_Nutzu.fillna("").str.startswith("MIV")]
    pk_geo.plot(ax=ax, color=BLUE, linewidth=0)
    gare.buffer(1000).boundary.plot(ax=ax, color=ORANGE, lw=1.2, ls="--")
    gare.plot(ax=ax, color=ORANGE, markersize=40, marker="s")
    share = pk_geo[pk_geo.intersects(gare.buffer(1000).iloc[0])].area.sum() / pk_geo.area.sum()
    ax.set_title("Mersch : chaussées (gris) et surfaces de stationnement (bleu), 2022")
    ax.text(0.01, 0.01, f"Cercle orange : 1 km autour de la gare (P+R) — {share:.0%} de la surface de "
            "stationnement de la commune", transform=ax.transAxes, color=INK2, fontsize=8.5)
    ax.set_axis_off()
    b = gare.buffer(2500).total_bounds
    ax.set_xlim(b[0], b[2]); ax.set_ylim(b[1], b[3])
    fig.savefig(OUT / "fig3_carte_stationnement.png", bbox_inches="tight")
    plt.show()
except Exception as e:  # carte facultative (geopandas absent ou fichier non généré)
    print(f"(carte non générée : {e.__class__.__name__})")

# %% [markdown]
# **Lecture :** rapportée aux voitures de ses habitants, Mersch a nettement *plus* de surface de stationnement
# public que la plupart des communes du pays et que ses voisines. **→ L'hypothèse B n'est pas soutenue** :
# créer des places supplémentaires n'est pas, a priori, la réponse.
#
# *Contrôle qualité :* les champs `Shape_Area` / `Shape_Length` livrés avec le fichier ne sont **pas** utilisables :
# ils surestiment toutes les surfaces d'un facteur constant ≈ 2,39 (longueurs ≈ 1,55), soit exactement la déformation
# de la projection Web Mercator à la latitude du Luxembourg (1/cos² 49,75°). Les surfaces sont donc recalculées à partir
# des géométries en LUREF (EPSG:2169). Le facteur étant quasi identique dans tout le pays, le *classement* des communes
# n'en dépend pas, mais les m² absolus seraient faux de 140 %. À signaler au producteur de la donnée.
#
# *Limites :* une surface n'est pas un nombre de places (allées, accès) ; l'inventaire ne dit pas si les places
# sont gratuites, payantes, à durée limitée ou réservées ; les communes centres (Mersch, Ettelbruck) ont
# logiquement plus de parkings car elles accueillent des visiteurs — c'est justement la question de l'hypothèse C.

# %% [markdown]
# ## 4. Hypothèse C — la pression des usagers extérieurs : le P+R de la gare
#
# *Source : API open data « P+R CFL » (data.public.lu), interrogée toutes les 10 minutes depuis le 1er décembre 2026
# (l'API ne donne que l'instant présent : l'historique n'existe que parce qu'on l'a collecté).*
#
# Le P+R de Mersch (405 places, ouvert en juin 2023) est gratuit 24 h pour qui poursuit en train, bus ou vélo.
# S'il est plein en journée, les navetteurs suivants se reportent sur les rues et parkings du centre.

# %% tags=["remove-input"]
fig, ax = plt.subplots(figsize=(11, 3.8))
colors = {"Mersch": BLUE, "Rodange": ORANGE, "Belval": AQUA}
for name, col in colors.items():
    s = pr[pr.name.str.strip() == name].dropna(subset=["currentTotalOccupancy"])
    ax.plot(s.t, 100 * s.currentTotalOccupancy, color=col, lw=2.5 if name == "Mersch" else 1.5,
            label=f"{name} ({int(s.totalCapacity.iloc[0])} places)", alpha=1 if name == "Mersch" else 0.8)
ax.axhline(37.67, color=GREY, ls="--", lw=1.2)
ax.text(pr.t.min(), 38.5, "Mersch, moyenne journalière en semaine juin 2023–fév. 2024 : 37,7 %",
        color=INK2, fontsize=8.5)
ax.axhline(100, color=LIGHT, lw=1)
ax.set_ylim(0, 105)
ax.set_ylabel("occupation (%)")
ax.set_title("Occupation des P+R CFL équipés de comptage")
import matplotlib.dates as mdates  # noqa: E402
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m\n%Hh", tz=pr.t.dt.tz))
ax.legend(frameon=False, loc="lower left", ncol=3)
fig.tight_layout()
fig.savefig(OUT / "fig4_pr_occupation.png", bbox_inches="tight")
plt.show()

# %% tags=["remove-input"]
prm["heure"] = prm.t.dt.hour
prof = prm.groupby(["semaine", "heure"]).occ.agg(["mean", "max", "count"]).reset_index()
if prm.semaine.any() and prm.t.dt.date.nunique() >= 2:
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for sem, col, lab in [(True, BLUE, "lundi–vendredi"), (False, GREY, "week-end")]:
        s = prof[prof.semaine == sem]
        if len(s):
            ax.plot(s.heure, s["mean"], color=col, lw=2.5 if sem else 1.8, marker="o", ms=4, label=lab)
    ax.axhline(100, color=LIGHT, lw=1)
    ax.set_xticks(range(0, 24, 2))
    ax.set_ylim(0, 105)
    ax.set_xlabel("heure")
    ax.set_ylabel("occupation moyenne (%)")
    ax.set_title("P+R Mersch : profil horaire moyen")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "fig5_pr_profil_horaire.png", bbox_inches="tight")
    plt.show()

daily = (prm[prm.semaine].groupby(prm.t.dt.date)
         .agg(moyenne=("occ", "mean"), pic=("occ", "max"), releves=("occ", "size")).round(0))
heures_90 = (prm[prm.semaine].occ >= 90).mean() * 24 * (prm.semaine.sum() > 0)
md(f"""**Jours de semaine relevés :** {len(daily)} — occupation moyenne **{occ_moy_sem:.0f} %**
(référence 2023-24, moyenne sur la journée : 37,7 %), pic **{daily.pic.max() if len(daily) else float('nan'):.0f} %**.
En moyenne, le P+R est occupé à 90 % ou plus pendant environ **{fr(heures_90, 1)} h par jour de semaine**.
*Une journée partielle (début ou fin de collecte) tire la moyenne vers le haut ou le bas : à lire avec prudence
tant que la collecte couvre moins d'une semaine complète.*""")
display(daily) if "display" in globals() else print(daily)

# %% [markdown]
# **Lecture :** la moyenne sur 24 h (comparable au 37,7 % officiel) et le pic en journée ne racontent pas la même
# chose : un P+R peut être à moitié vide *en moyenne* et plein *aux heures qui comptent*. Si le pic de jour
# approche 100 %, les navetteurs arrivés après le remplissage se garent ailleurs — probablement autour de la gare
# et dans le centre. C'est cohérent avec un problème de type C.
#
# *Limites :* une semaine de décembre n'est pas une année (vacances, météo) ; l'API ne distingue pas abonnés et
# usagers occasionnels ; on ne voit que le P+R, pas les rues voisines.

# %% [markdown]
# ## 5. Ce que cela suggère pour la réponse à la commune
#
# 1. **Prendre la plainte au sérieux, mais la requalifier** : les données ouvertes ne montrent ni une explosion de la
#    demande des habitants, ni un déficit d'offre par rapport aux communes comparables. Le problème décrit est
#    vraisemblablement **localisé** (gare, centre) et **horaire** (journées de semaine).
# 2. **Questions à poser à la commune avant toute décision**, car elles tranchent entre les hypothèses :
#    - *Où* et *quand* les gens ne trouvent-ils pas de place ? (rues, quartiers, plages horaires)
#    - *Qui* sont « les gens » : résidents, clients des commerces, navetteurs, personnel des administrations et écoles ?
#    - Quelle réglementation existe aujourd'hui (zones à durée limitée, vignettes résidentielles, tarifs) et est-elle contrôlée ?
#    - La commune dispose-t-elle de comptages ou d'un plan de stationnement ?
# 3. **Pistes si l'hypothèse C se confirme** (coût faible, sans consommer de sol) : vignettes résidentielles et durée
#    limitée autour de la gare, tarification cohérente avec le P+R, information en temps réel sur la disponibilité
#    du P+R, rabattement bus/vélo vers la gare depuis les localités de la commune. Une extension du P+R ne se
#    justifierait que si son pic de semaine reste durablement proche de 100 %.
# 4. **Outil existant à mobiliser** : le guide « parken.lu » du ministère (transports.public.lu) décrit déjà la
#    démarche d'un plan de stationnement communal et le conseil de la Commission de circulation de l'État.

# %% [markdown]
# ## 6. Limites et ce que je ferais avec plus de temps
#
# - **Mesurer l'occupation des rues**, seule mesure directe de « ne pas trouver de place » : relevé de terrain
#   (passages à heures fixes, éventuellement lecture de plaques anonymisée pour distinguer résidents et navetteurs),
#   ou données de la commune (horodateurs, contrôles, demandes de vignettes).
# - **Historique d'occupation du P+R** auprès des CFL (depuis 2023), pour remplacer une semaine de relevés par
#   deux ans et voir la tendance.
# - **Origine des navetteurs** : flux domicile-travail du recensement 2021 (STATEC) et fréquentation de la gare de
#   Mersch, pour estimer la demande de rabattement vers la gare.
# - **Places privées** : nombre de logements avec garage (cadastre / PAP), pour compléter l'offre publique.
# - **Communes de comparaison** : une sélection plus rigoureuse (typologie fonctionnelle du PDAT) et une analyse de
#   sensibilité du classement.
# - **Données écartées** : OpenStreetMap (132 parkings à Mersch, mais capacité renseignée pour 34 seulement : trop
#   incomplet pour un chiffrage) ; permis de conduire (au niveau national seulement, pas communal) ; panneaux de
#   signalisation de l'inventaire MMTP (aucun panneau d'interdiction de stationner recensé à Mersch : inventaire
#   manifestement partiel sur ce point).
#
# ---
# **Sources** (toutes réutilisables librement) : RNPP — population par localité (data.public.lu, CC0) ;
# SNCA — types de véhicules par localité (data.public.lu, CC0) ; MMTP — utilisation du sol pour les transports 2022
# (data.public.lu, CC0) ; CFL — API open data P+R (data.public.lu) ; Chambre des Députés — réponse à la question
# parlementaire n° 332 (19 mars 2024).
