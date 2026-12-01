"""Nettoyage et agrégation des fichiers DVF : load_raw -> clean_sales -> build_tables."""

import pandas as pd

# Colonnes lues.
COLONNES = [
    "No disposition",
    "Date mutation",
    "Nature mutation",
    "Valeur fonciere",
    "Code postal",
    "Commune",
    "Code departement",
    "Code commune",
    "Type local",
    "Surface reelle bati",
    "Nombre pieces principales",
]

# Codes lus en texte (Corse "2A", zéros en tête).
TYPES = {
    "No disposition": str,
    "Code postal": str,
    "Commune": str,
    "Code departement": str,
    "Code commune": str,
    "Type local": str,
    "Nature mutation": str,
}

# DVF n'a pas d'identifiant de vente : on la reconstitue avec ces colonnes.
CLE_MUTATION = [
    "Date mutation",
    "Valeur fonciere",
    "Code departement",
    "Code commune",
    "No disposition",
]

LOGEMENTS = ["Appartement", "Maison"]
LOCAL_COMMERCIAL = "Local industriel. commercial ou assimilé"

# Seuils de valeurs aberrantes.
SURFACE_MIN, SURFACE_MAX = 9, 1000        # m²
PRIX_M2_MIN, PRIX_M2_MAX = 300, 30_000    # €/m²


def load_raw(path):
    """Lit un fichier DVF brut."""
    return pd.read_csv(
        path,
        sep="|",
        decimal=",",
        usecols=COLONNES,
        dtype=TYPES,
        low_memory=False,
    )


def clean_sales(df, source=""):
    """Une ligne par vente d'un seul logement. Renvoie (ventes, entonnoir)."""
    entonnoir = []

    def etape(nom, n):
        entonnoir.append({"source": source, "etape": nom, "n": int(n)})

    etape("1. Lignes brutes", len(df))

    df = df[df["Nature mutation"] == "Vente"].copy()
    etape("2. Nature = Vente", len(df))

    df = df.dropna(subset=["Valeur fonciere"])
    etape("3. Prix renseigné", len(df))

    df["Date mutation"] = pd.to_datetime(df["Date mutation"], format="%d/%m/%Y")

    df["id_vente"] = df.groupby(CLE_MUTATION, sort=False, dropna=False).ngroup()
    etape("4. Ventes distinctes (toutes natures de biens)", df["id_vente"].nunique())

    df["est_logement"] = df["Type local"].isin(LOGEMENTS)
    df["est_commercial"] = df["Type local"] == LOCAL_COMMERCIAL
    par_vente = df.groupby("id_vente").agg(
        n_logements=("est_logement", "sum"),
        n_commerciaux=("est_commercial", "sum"),
    )

    # Un seul logement, sans local commercial (caves et parkings tolérés).
    ids_ok = par_vente.index[
        (par_vente["n_logements"] == 1) & (par_vente["n_commerciaux"] == 0)
    ]
    etape("5a. Ventes contenant au moins 1 logement",
          (par_vente["n_logements"] >= 1).sum())
    df = df[df["id_vente"].isin(ids_ok) & df["est_logement"]]
    etape("5b. Ventes d'un seul logement", len(df))

    df = df[df["Surface reelle bati"].between(SURFACE_MIN, SURFACE_MAX)]
    etape(f"6. Surface entre {SURFACE_MIN} et {SURFACE_MAX} m²", len(df))

    df["prix_m2"] = df["Valeur fonciere"] / df["Surface reelle bati"]

    df = df[df["prix_m2"].between(PRIX_M2_MIN, PRIX_M2_MAX)]
    etape(f"7. Prix entre {PRIX_M2_MIN} et {PRIX_M2_MAX:,} €/m²".replace(",", " "),
          len(df))

    dep = df["Code departement"].str.zfill(2)
    commune = df["Code commune"].str.zfill(3)
    # Code INSEE : "75" + "056" ; DOM : "971" + "101" -> "97101".
    code_insee = dep.str[:2] + commune
    nom_commune = df["Commune"]

    # Regroupe les arrondissements de Paris, Lyon et Marseille.
    for prefixe, code_ville, nom_ville in [
        ("751", "75056", "PARIS"),
        ("6938", "69123", "LYON"),
        ("132", "13055", "MARSEILLE"),
    ]:
        arrondissement = code_insee.str.startswith(prefixe)
        code_insee = code_insee.mask(arrondissement, code_ville)
        nom_commune = nom_commune.mask(arrondissement, nom_ville)
    propre = pd.DataFrame({
        "date": df["Date mutation"],
        "annee": df["Date mutation"].dt.year,
        "mois": df["Date mutation"].dt.to_period("M").dt.to_timestamp(),
        "departement": dep,
        "code_insee": code_insee,
        "commune": nom_commune,
        "code_postal": df["Code postal"],
        "type": df["Type local"],
        "prix": df["Valeur fonciere"],
        "surface": df["Surface reelle bati"],
        "pieces": df["Nombre pieces principales"],
        "prix_m2": df["prix_m2"].round(0),
    }).reset_index(drop=True)

    return propre, entonnoir


def count_duplicate_lines(path):
    """Lignes en double dans le fichier brut, toutes colonnes comprises."""
    vues, doublons = set(), 0
    with open(path, "rb") as f:
        next(f)  # en-tête
        for ligne in f:
            h = hash(ligne)
            if h in vues:
                doublons += 1
            else:
                vues.add(h)
    return doublons


def check_quality(raw, propre, path, annee_attendue=None):
    """Contrôles de validation d'un fichier."""
    controles = {
        "source": path.stem,
        "lignes_brutes": len(raw),
        "doublons_exacts": count_duplicate_lines(path),
        "prix_manquants_pct": round(raw["Valeur fonciere"].isna().mean() * 100, 2),
        "surface_manquante_pct": round(raw["Surface reelle bati"].isna().mean() * 100, 2),
        "date_min": propre["date"].min(),
        "date_max": propre["date"].max(),
    }
    if annee_attendue is not None:
        controles["dates_hors_annee"] = int((propre["annee"] != annee_attendue).sum())
    return controles


def _stats(groupe):
    """Nombre de ventes et médianes d'un groupe."""
    return groupe.agg(
        n_ventes=("prix", "size"),
        prix_m2_median=("prix_m2", "median"),
        prix_median=("prix", "median"),
        surface_mediane=("surface", "median"),
    ).reset_index()


def build_tables(ventes):
    """Tables agrégées utilisées par le dashboard."""
    # Période récente : 12 derniers mois disponibles.
    dernier_mois = ventes["mois"].max()
    debut = dernier_mois - pd.DateOffset(months=11)
    recent = ventes[ventes["mois"] >= debut]

    def _periode(table):
        table["periode_debut"] = debut
        table["periode_fin"] = dernier_mois
        return table

    return {
        # Étude A
        "mensuel": _stats(ventes.groupby(["mois", "type"])),
        "mensuel_dep": _stats(ventes.groupby(["mois", "departement", "type"])),
        # Étude B
        "dep_12m": _periode(_stats(recent.groupby(["departement", "type"]))),
        "commune_12m": _periode(_stats(
            recent.groupby(["departement", "code_insee", "commune", "type"])
        )),
        "dep_annee": _stats(ventes.groupby(["annee", "departement", "type"])),
    }
