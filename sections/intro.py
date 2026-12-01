"""Introduction."""

import streamlit as st


def render(tables):
    mensuel = tables["mensuel"]
    par_an = mensuel.assign(annee=mensuel["mois"].dt.year).groupby("annee")["n_ventes"].sum()
    baisse = (par_an.get(2024) / par_an.get(2022) - 1) * 100 if {2022, 2024} <= set(par_an.index) else None

    st.header("Pourquoi cette question ?")
    if baisse is not None:
        st.markdown(
            f"Entre 2022 et 2024, le nombre de ventes de logements anciens a chuté de "
            f"**{abs(baisse):.0f} %** en France. Dans le même temps, le taux moyen des "
            f"crédits immobiliers est passé d'environ **1 %** à plus de **4 %**."
        )

    st.markdown(
        """
**Pour qui ?** Un **primo-accédant** : il achète à crédit, avec un budget limité.

**La question :** *depuis la hausse des taux, le marché immobilier s'est-il retourné,
et où un primo-accédant peut-il encore acheter ?*

**Le parcours :**
1. **Le marché** : comment ont évolué les ventes et les prix depuis 2021 ?
2. **Le territoire** : où sont les prix aujourd'hui, où ont-ils baissé, et combien de m² peut-on s'offrir ?
3. **La qualité des données** : comment les chiffres ont été construits, et leurs limites.
4. **Les conclusions** : ce qu'il faut en retenir.
        """
    )

    with st.expander("ℹ️ Les données en bref"):
        st.markdown(
            """
- **Source** : *Demandes de valeurs foncières* (DVF), publiées par la DGFiP sur data.gouv.fr.
  Elles recensent les ventes immobilières enregistrées par les notaires.
- **Période** : juillet 2021 → juin 2026 (data.gouv.fr ne conserve que les 5 dernières années).
- **Périmètre** : ventes d'**un seul** appartement ou d'une seule maison, dans l'**ancien**
  (les ventes sur plan, échanges et adjudications sont exclus).
- **Indicateur principal** : le **prix médian au m²**, plus robuste que la moyenne
  face aux ventes extrêmes (certaines dépassent le milliard d'euros).
- **Non couverts** : Bas-Rhin, Haut-Rhin, Moselle et Mayotte.
            """
        )
