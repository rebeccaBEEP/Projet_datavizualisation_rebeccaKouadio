"""Calculs de l'étude B : capacité d'emprunt et surface achetable."""

# Taux moyens hors assurance (Observatoire Crédit Logement/CSA).
TAUX_2021 = 1.06   # décembre 2021
TAUX_2023 = 4.20   # T4 2023
TAUX_2026 = 3.24   # T2 2026

# Scénario de référence.
MENSUALITE_REF = 1000   # €/mois
DUREE_REF = 25          # ans
APPORT_REF = 20_000     # €


def capacite_emprunt(mensualite, taux_annuel_pct, duree_ans):
    """Montant empruntable, hors assurance : mensualité × (1 − (1 + r)^−n) / r."""
    r = taux_annuel_pct / 100 / 12
    n = duree_ans * 12
    if r == 0:
        return mensualite * n
    return mensualite * (1 - (1 + r) ** -n) / r


def budget_total(mensualite, taux_annuel_pct, duree_ans, apport=0,
                 frais_notaire_pct=8):
    """Prix d'achat maximal : prix × (1 + frais de notaire) = emprunt + apport."""
    total = capacite_emprunt(mensualite, taux_annuel_pct, duree_ans) + apport
    return total / (1 + frais_notaire_pct / 100)


def ajouter_surface_achetable(table, budget):
    """Ajoute la surface achetable (m²) avec `budget` au prix médian."""
    table = table.copy()
    table["surface_achetable"] = (budget / table["prix_m2_median"]).round(0)
    return table


def lisser(df, colonne, fenetre=3, groupe="type"):
    """Moyenne mobile sur `fenetre` mois, par groupe."""
    df = df.sort_values("mois").copy()
    df[colonne + "_lisse"] = df.groupby(groupe)[colonne].transform(
        lambda s: s.rolling(fenetre, min_periods=1).mean()
    )
    return df


def prix_pondere(df):
    """Moyenne des prix médians mensuels pondérée par le nombre de ventes
    (approximation de la médiane sur la période)."""
    if df.empty or df["n_ventes"].sum() == 0:
        return float("nan")
    return (df["prix_m2_median"] * df["n_ventes"]).sum() / df["n_ventes"].sum()
