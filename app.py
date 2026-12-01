"""Dashboard Streamlit : le marché immobilier après la hausse des taux."""

import pandas as pd
import streamlit as st

from sections import conclusions, deep_dives, intro, overview, quality
from utils.analysis import (
    APPORT_REF, DUREE_REF, MENSUALITE_REF, TAUX_2026, budget_total, prix_pondere,
)
from utils.io import SOURCE_DONNEES, load_geojson, load_tables
from utils.viz import fmt

st.set_page_config(
    page_title="Immobilier : acheter après la hausse des taux",
    page_icon="🏠",
    layout="wide",
)

tables = load_tables()
geojson = load_geojson()

# Filtres
with st.sidebar:
    st.header("Filtres")

    type_bien = st.radio(
        "Type de bien", ["Appartement", "Maison"],
        help="S'applique aux indicateurs, aux cartes et aux classements. "
             "Les courbes montrent toujours les deux types pour les comparer.",
    )

    deps = (tables["dep_12m"][["departement", "nom"]].drop_duplicates()
            .sort_values("departement"))
    options_dep = ["France entière"] + [f"{d} – {n}" for d, n in deps.itertuples(index=False)]
    choix_dep = st.selectbox("Territoire", options_dep,
                             help="Filtre les courbes et les indicateurs.")
    departement = None if choix_dep == "France entière" else choix_dep.split(" – ")[0]

    mois = sorted(tables["mensuel"]["mois"].unique())
    periode = st.select_slider(
        "Période", options=mois, value=(mois[0], mois[-1]),
        format_func=lambda m: pd.Timestamp(m).strftime("%m/%Y"),
    )

    with st.expander("Réglages avancés"):
        n_min_dep = st.slider(
            "Ventes minimum par département", 50, 1000, 100, step=50,
            help="Une médiane calculée sur peu de ventes est instable. "
                 "Augmenter ce seuil permet de tester la robustesse des cartes.",
        )

    st.divider()
    st.caption(SOURCE_DONNEES)

filtres = {
    "type": type_bien,
    "departement": departement,
    "nom_territoire": choix_dep.split(" – ")[-1],
    "debut": pd.Timestamp(periode[0]),
    "fin": pd.Timestamp(periode[1]),
    "n_min_dep": n_min_dep,
}

# Série filtrée pour les indicateurs
if departement is None:
    serie = tables["mensuel"]
else:
    serie = tables["mensuel_dep"][tables["mensuel_dep"]["departement"] == departement]
serie = serie[serie["type"] == type_bien]
dans_periode = serie[serie["mois"].between(filtres["debut"], filtres["fin"])]

# En-tête
st.title("🏠 Acheter son premier logement après la hausse des taux")
st.caption(
    f"{filtres['nom_territoire']} · {type_bien.lower()}s · "
    f"{filtres['debut']:%m/%Y} → {filtres['fin']:%m/%Y}"
)

# Indicateurs
fin_periode = dans_periode["mois"].max()
dernier_trim = dans_periode[dans_periode["mois"] > fin_periode - pd.DateOffset(months=3)]
annee_avant = serie[serie["mois"].between(
    fin_periode - pd.DateOffset(months=14), fin_periode - pd.DateOffset(months=12))]

prix_recent = prix_pondere(dernier_trim)
prix_avant = prix_pondere(annee_avant)
budget_actuel = budget_total(MENSUALITE_REF, TAUX_2026, DUREE_REF, APPORT_REF)

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Ventes sur la période", fmt(dans_periode["n_ventes"].sum()),
    help="Ventes d'un seul logement (marché de l'ancien), après nettoyage.",
)
c2.metric(
    "Prix médian au m² récent",
    "–" if pd.isna(prix_recent) else fmt(prix_recent, "€"),
    delta=None if pd.isna(prix_avant) or pd.isna(prix_recent)
    else f"{(prix_recent / prix_avant - 1) * 100:+.1f} % sur un an".replace(".", ","),
    help="3 derniers mois de la période : moyenne des prix médians mensuels, pondérée par le nombre de ventes.",
)
c3.metric(
    "Budget d'achat type", fmt(budget_actuel, "€"),
    help=f"{fmt(MENSUALITE_REF, '€')}/mois sur {DUREE_REF} ans à {fmt(TAUX_2026, '%', 2)} "
         f"(T2 2026), apport de {fmt(APPORT_REF, '€')}, frais de notaire de 8 % déduits. "
         "Le simulateur plus bas permet de tester d'autres hypothèses.",
)
c4.metric(
    "Surface achetable avec ce budget",
    "–" if pd.isna(prix_recent) else fmt(budget_actuel / prix_recent, "m²"),
    help="Budget d'achat type ÷ prix médian au m² récent du territoire choisi.",
)

# Sections
intro.render(tables)
st.divider()
overview.render(tables, filtres)
st.divider()
deep_dives.render(tables, geojson, filtres)
st.divider()
quality.render(tables)
st.divider()
conclusions.render()
