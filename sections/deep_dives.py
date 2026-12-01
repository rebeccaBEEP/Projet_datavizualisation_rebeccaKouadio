"""Étude B : où un primo-accédant peut-il encore acheter ?"""

import pandas as pd
import streamlit as st

from utils.analysis import (
    APPORT_REF, DUREE_REF, MENSUALITE_REF, TAUX_2021, TAUX_2023, TAUX_2026,
    ajouter_surface_achetable, budget_total,
)
from utils.viz import barres_classement, carte_departements, fmt, nuage


def _ligne_territoire(table, f, colonne, format_valeur):
    """Rang du département sélectionné."""
    if f["departement"] is None:
        return
    ligne = table[table["departement"] == f["departement"]]
    if ligne.empty:
        st.info(f"{f['nom_territoire']} : pas assez de ventes pour être affiché.")
        return
    rang = int(table[colonne].rank(ascending=False, method="min")[ligne.index[0]])
    st.info(f"📍 **{f['nom_territoire']}** : {format_valeur(ligne[colonne].iloc[0])} "
            f"— rang {rang} sur {len(table)} (du plus élevé au plus bas).")


def render(tables, geojson, f):
    t, n_min = f["type"], f["n_min_dep"]
    dep = tables["dep_12m"]
    dep = dep[(dep["type"] == t) & (dep["n_ventes"] >= n_min)].copy()
    debut, fin = dep["periode_debut"].iloc[0], dep["periode_fin"].iloc[0]
    metropole = dep[dep["departement"].str.len() == 2]

    st.header("2. Le territoire : où peut-on encore acheter ?")
    st.caption(f"Période : 12 derniers mois disponibles ({debut:%m/%Y} → {fin:%m/%Y}). "
               f"Départements avec au moins {n_min} ventes.")

    # B1 : les prix aujourd'hui
    plus_cher = metropole.loc[metropole["prix_m2_median"].idxmax()]
    moins_cher = metropole.loc[metropole["prix_m2_median"].idxmin()]
    st.subheader("Des prix qui varient de 1 à "
                 f"{plus_cher['prix_m2_median'] / moins_cher['prix_m2_median']:.0f} selon le département")
    st.markdown(
        f"Un m² ({t.lower()}) coûte **{fmt(plus_cher['prix_m2_median'], '€')}** à "
        f"{plus_cher['nom']}, contre **{fmt(moins_cher['prix_m2_median'], '€')}** en "
        f"{moins_cher['nom']}. Les marchés les plus chers sont la région parisienne, "
        "le littoral et la montagne."
    )
    _ligne_territoire(dep, f, "prix_m2_median", lambda v: fmt(v, "€/m²"))

    onglet_carte, onglet_bas, onglet_haut = st.tabs(
        ["🗺️ Carte", "Les 10 plus abordables", "Les 10 plus chers"])
    with onglet_carte:
        st.plotly_chart(carte_departements(
            metropole, "prix_m2_median", geojson,
            titre=f"Prix médian au m² ({t.lower()}s)", libelle="€/m²",
            hover={"prix_m2_median": ":,.0f", "n_ventes": ":,", "departement": True},
        ), width="stretch")
        st.caption("Description : carte des départements métropolitains, du clair (moins cher) "
                   "au foncé (plus cher). En blanc : départements non couverts par DVF "
                   "(Alsace-Moselle) ou sous le seuil de ventes.")
    for onglet, table, haut, couleur, titre in [
        (onglet_bas, dep.nsmallest(10, "prix_m2_median"), False, "#257de0", "plus abordables"),
        (onglet_haut, dep.nlargest(10, "prix_m2_median"), True, "#0e3d7e", "plus chers"),
    ]:
        with onglet:
            table = table.assign(etiquette=table["prix_m2_median"].map(lambda v: fmt(v, "€")))
            st.plotly_chart(barres_classement(
                table, x="prix_m2_median", y="nom", texte="etiquette",
                titre=f"Les 10 départements les {titre} (€/m² médian)",
                libelle_x="Prix médian (€/m²)", couleur=couleur,
                hover={"n_ventes": ":,"}, plus_grand_en_haut=haut,
            ), width="stretch")

    # B2 : évolution depuis 2022
    pic = tables["dep_annee"]
    pic = pic[(pic["annee"] == 2022) & (pic["type"] == t) & (pic["n_ventes"] >= n_min)]
    evol = dep.merge(pic[["departement", "prix_m2_median"]], on="departement",
                     suffixes=("", "_2022"))
    evol["evolution_pct"] = ((evol["prix_m2_median"] / evol["prix_m2_median_2022"] - 1)
                             * 100).round(1)
    corr = evol["prix_m2_median_2022"].corr(evol["evolution_pct"])
    part_baisse = (evol["evolution_pct"] < 0).mean()

    lien_negatif = corr < -0.2
    st.subheader("Depuis 2022, plus un marché était cher, plus il a baissé"
                 if lien_negatif else
                 "Depuis 2022, pas de lien net entre niveau de prix et évolution")
    st.markdown(
        f"**{part_baisse:.0%}** des départements sont en baisse par rapport à 2022. "
        f"La corrélation entre le prix de 2022 et l'évolution est de **{corr:.2f}**"
        + (" : plus un département était cher, plus ses prix ont reculé. "
           "Une hypothèse cohérente avec ce constat : des acheteurs au budget réduit "
           "se sont reportés vers les zones moins chères."
           if lien_negatif else ".")
    )
    _ligne_territoire(evol, f, "evolution_pct",
                      lambda v: f"{v:+.1f} % depuis 2022".replace(".", ","))

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(carte_departements(
            evol[evol["departement"].str.len() == 2], "evolution_pct", geojson,
            divergente=True, titre="Évolution du prix médian au m² depuis 2022",
            libelle="Évolution (%)",
            hover={"evolution_pct": ":+.1f", "prix_m2_median_2022": ":,.0f",
                   "prix_m2_median": ":,.0f", "departement": True},
        ), width="stretch")
        st.caption("Description : rouge = baisse, bleu = hausse, gris = stable. "
                   "Comparaison de l'année 2022 avec les 12 derniers mois, en prix nominaux.")
    with col2:
        st.plotly_chart(nuage(
            evol, "prix_m2_median_2022", "evolution_pct",
            "Les départements les plus chers ont-ils le plus baissé ?",
            "Prix médian en 2022 (€/m²)", "Évolution depuis 2022 (%)",
        ), width="stretch")
        st.caption("Description : chaque point est un département. Les points sous la "
                   "ligne pointillée ont vu leur prix baisser.")

    # B3 : simulateur de crédit (what-if)
    st.subheader("Simulateur : combien puis-je acheter, et où ?")
    st.markdown("Modifiez les paramètres : toutes les valeurs ci-dessous se mettent à jour.")
    s1, s2, s3, s4 = st.columns(4)
    mensualite = s1.slider("Mensualité (€/mois)", 500, 3000, MENSUALITE_REF, step=50)
    duree = s2.select_slider("Durée (ans)", [15, 20, 25], value=DUREE_REF)
    apport = s3.slider("Apport (€)", 0, 150_000, APPORT_REF, step=5_000)
    taux = s4.slider("Taux du crédit (%)", 0.5, 6.0, TAUX_2026, step=0.01,
                     help=f"Taux moyen T2 2026 : {fmt(TAUX_2026, '%', 2)} "
                          "(Observatoire Crédit Logement/CSA).")

    budget = budget_total(mensualite, taux, duree, apport)
    budget_2021 = budget_total(mensualite, TAUX_2021, duree, apport)
    b1, b2, b3 = st.columns(3)
    b1.metric("Votre budget d'achat", fmt(budget, "€"),
              delta=f"{(budget / budget_2021 - 1) * 100:+.0f} % par rapport à fin 2021",
              delta_color="normal",
              help="Emprunt + apport, frais de notaire (8 %) déduits. Hors assurance.")
    b2.metric(f"Mêmes paramètres au taux de fin 2021 ({fmt(TAUX_2021, '%', 2)})",
              fmt(budget_2021, "€"))
    b3.metric(f"Au taux record de fin 2023 ({fmt(TAUX_2023, '%', 2)})",
              fmt(budget_total(mensualite, TAUX_2023, duree, apport), "€"))

    surf = ajouter_surface_achetable(dep, budget)
    n_t2 = (surf["surface_achetable"] >= 45).sum()
    n_t3 = (surf["surface_achetable"] >= 65).sum()
    st.markdown(
        f"Avec **{fmt(budget, '€')}**, on peut acheter l'équivalent d'un **T2 (≈ 45 m²)** "
        f"dans **{n_t2} départements sur {len(surf)}**, et d'un **T3 (≈ 65 m²)** "
        f"dans **{n_t3}**."
    )

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(carte_departements(
            surf[surf["departement"].str.len() == 2], "surface_achetable", geojson,
            titre=f"Surface achetable avec {fmt(budget, '€')}", libelle="m²",
            hover={"surface_achetable": ":.0f", "prix_m2_median": ":,.0f",
                   "departement": True},
        ), width="stretch")
        st.caption("Description : surface (m²) qu'on peut acheter au prix médian du "
                   "département. Plus c'est foncé, plus la surface est grande.")
    with col2:
        villes = tables["commune_12m"]
        villes = villes[(villes["type"] == t) & (villes["n_ventes"] >= 30)]
        villes = ajouter_surface_achetable(villes.nlargest(15, "n_ventes"), budget)
        villes["commune"] = villes["commune"].str.title()
        villes["etiquette"] = villes["surface_achetable"].map(lambda v: fmt(v, "m²"))
        st.plotly_chart(barres_classement(
            villes, x="surface_achetable", y="commune", texte="etiquette",
            titre="… et dans les 15 plus grands marchés",
            libelle_x="Surface achetable (m²)",
            hover={"prix_m2_median": ":,.0f", "n_ventes": ":,"},
        ), width="stretch")
        st.caption("Description : les 15 communes avec le plus de ventes sur 12 mois. "
                   "Paris, Lyon et Marseille regroupent leurs arrondissements.")

    with st.expander("Hypothèses du simulateur"):
        st.markdown(
            """
- Prêt à taux fixe et mensualités constantes : `capital = mensualité × (1 − (1+r)^−n) / r`.
- Frais de notaire ≈ 8 % du prix (ancien). Assurance emprunteur et frais de garantie non inclus.
- Les revenus et la règle des 35 % d'endettement ne sont pas pris en compte.
- La surface achetable est un **ordre de grandeur** pour un bien « médian » : à l'intérieur
  d'un département, les prix varient fortement (ville-centre, périphérie, rural).
- Taux : Observatoire Crédit Logement/CSA (moyennes toutes durées, hors assurance).
            """
        )
