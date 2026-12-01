"""Chargement des données de l'app."""

import json
from pathlib import Path

import pandas as pd
import streamlit as st


RACINE = Path(__file__).resolve().parent.parent
PROCESSED = RACINE / "data" / "processed"
GEOJSON = RACINE / "data" / "geo" / "departements.geojson"

TABLES = [
    "mensuel", "mensuel_dep", "dep_annee", "dep_12m", "commune_12m",
    "qualite_entonnoir", "qualite_controles",
]
NOMS_DOM = {"971": "Guadeloupe", "972": "Martinique", "973": "Guyane", "974": "La Réunion"}

SOURCE_DONNEES = (
    "Source : Demandes de valeurs foncières (DVF), DGFiP — data.gouv.fr — "
    "Licence Ouverte 2.0. Taux de crédit : Observatoire Crédit Logement/CSA."
)


@st.cache_data(show_spinner=False)
def load_geojson():
    with open(GEOJSON, encoding="utf-8") as f:
        return json.load(f)


@st.cache_data(show_spinner="Chargement des données…")
def load_tables():
    """Lit les tables créées par build_data.py."""
    geo = load_geojson()
    noms = {f["properties"]["code"]: f["properties"]["nom"] for f in geo["features"]}
    noms.update(NOMS_DOM)

    tables = {nom: pd.read_parquet(PROCESSED / f"{nom}.parquet") for nom in TABLES}
    for table in tables.values():
        if "departement" in table.columns:
            table["nom"] = table["departement"].map(noms).fillna(table["departement"])
    return tables
