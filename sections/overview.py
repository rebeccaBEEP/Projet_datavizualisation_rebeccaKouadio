"""Étude A : comment ont évolué les ventes et les prix ?"""

import streamlit as st

from utils.analysis import lisser
from utils.viz import courbe_temps


def _variation_annuelle(serie, type_bien, a, b):
    """Variation (%) du nombre de ventes entre deux années complètes."""
    s = serie[serie["type"] == type_bien]
    par_an = s.groupby(s["mois"].dt.year)["n_ventes"].sum()
    if a in par_an.index and b in par_an.index:
        return (par_an[b] / par_an[a] - 1) * 100
    return None


def _pic_creux(serie, type_bien):
    """Pic du prix lissé puis creux qui suit : (pic, date_pic, creux, date_creux)."""
    s = serie[serie["type"] == type_bien].set_index("mois")["prix_m2_median_lisse"]
    date_pic = s.idxmax()
    apres = s[s.index >= date_pic]
    date_creux = apres.idxmin()
    return s[date_pic], date_pic, apres[date_creux], date_creux


def render(tables, f):
    st.header("1. Le marché : moins de ventes, des prix qui résistent")

    if f["departement"] is None:
        serie = tables["mensuel"]
    else:
        serie = tables["mensuel_dep"][tables["mensuel_dep"]["departement"] == f["departement"]]

    serie = lisser(lisser(serie, "n_ventes"), "prix_m2_median")
    periode = serie[serie["mois"].between(f["debut"], f["fin"])]

    if periode.empty:
        st.warning("Aucune donnée pour cette sélection.")
        return

    baisse = _variation_annuelle(serie, f["type"], 2022, 2024)
    pic, d_pic, creux, d_creux = _pic_creux(serie, f["type"])
    recul_prix = (creux / pic - 1) * 100

    if baisse is not None:
        st.markdown(
            f"**En bref ({f['nom_territoire']}, {f['type'].lower()}s)** : les ventes ont varié de "
            f"**{baisse:+.0f} %** entre 2022 et 2024, alors que le prix médian au m² n'a reculé que de "
            f"**{abs(recul_prix):.0f} %** au plus fort de la crise "
            f"({d_pic:%m/%Y} → {d_creux:%m/%Y})."
            + (" Le marché s'est ajusté **par les volumes plutôt que par les prix**."
               if baisse < 0 and abs(baisse) > 2 * abs(recul_prix) else "")
        )

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(
            courbe_temps(periode, "n_ventes_lisse",
                         "Le nombre de ventes a fortement chuté…",
                         "Ventes par mois (moyenne mobile 3 mois)", zero=True),
            width="stretch",
        )
        st.caption(
            "Description : nombre de ventes mensuelles, lissé sur 3 mois, pour les appartements "
            "et les maisons. La bande grise indique la période de hausse des taux de la BCE "
            "(juillet 2022 – septembre 2023). L'axe commence à 0."
        )
    with col2:
        st.plotly_chart(
            courbe_temps(periode, "prix_m2_median_lisse",
                         "… mais les prix n'ont que légèrement reculé",
                         "Prix médian (€/m², moyenne mobile 3 mois)"),
            width="stretch",
        )
        st.caption(
            "Description : prix médian au m² mensuel, lissé sur 3 mois. L'axe ne commence pas "
            "à 0 pour rendre visibles des variations de quelques pourcents."
        )

    with st.expander("Comment lire ces courbes ? (méthode et précautions)"):
        st.markdown(
            """
- **Lissage** : chaque point est la moyenne du mois et des deux précédents, pour atténuer
  les pics saisonniers (beaucoup de ventes l'été, avant la rentrée).
- **Coïncidence ≠ cause** : la chute coïncide avec la hausse des taux, mais d'autres
  facteurs ont pu jouer (inflation, confiance des ménages, offre de biens).
- **Prix nominaux** : l'inflation n'est pas déduite ; en euros constants, la baisse réelle est plus forte.
- **Effet de composition** : la médiane dépend des biens vendus ; si l'on vend moins
  de petites surfaces chères, la médiane baisse sans que les prix aient vraiment changé.
            """
        )
