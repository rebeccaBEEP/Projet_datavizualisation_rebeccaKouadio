"""Conclusions."""

import streamlit as st

from utils.analysis import (
    APPORT_REF, DUREE_REF, MENSUALITE_REF, TAUX_2021, TAUX_2023, TAUX_2026, budget_total,
)
from utils.viz import fmt


def render():
    st.header("4. Ce qu'il faut retenir")

    b21, b23, b26 = (budget_total(MENSUALITE_REF, taux, DUREE_REF, APPORT_REF)
                     for taux in (TAUX_2021, TAUX_2023, TAUX_2026))

    st.success(
        f"""
**1. Le marché s'est ajusté par les volumes, pas par les prix.**
Les ventes se sont effondrées entre 2022 et 2024, mais les prix n'ont reculé que de quelques pourcents.

**2. Pour un acheteur à crédit, c'est le taux qui a tout changé.**
À 1 000 €/mois sur 25 ans, le budget d'achat est passé de {fmt(b21, '€')} (fin 2021)
à {fmt(b23, '€')} (fin 2023), soit **{(b23 / b21 - 1) * 100:.0f} %**, bien plus que la baisse des prix.
Il reste à {fmt(b26, '€')} au taux de mi-2026.

**3. Le territoire s'est rééquilibré.**
Les marchés chers (Paris, petite couronne) ont baissé, tandis que les départements abordables,
où se reportent les acheteurs, ont continué de monter.
        """
    )

    st.markdown(
        """
### Implications pour un primo-accédant
- Acheter n'est **pas devenu plus facile** qu'en 2021 : la baisse des prix ne compense pas la hausse des taux.
- Les grandes métropoles restent hors de portée pour un budget moyen (quelques dizaines de m² à Paris) ;
  les opportunités se trouvent plutôt dans les villes moyennes et les départements abordables.
- Le **taux** et la **durée** du crédit pèsent autant que le prix au m² : il vaut la peine de
  tester plusieurs scénarios dans le simulateur.

### Pour aller plus loin
- Corriger les prix de l'**inflation** (indice des prix INSEE) pour raisonner en euros constants.
- Descendre à l'échelle de la **commune** ou de l'**IRIS** pour affiner les cartes.
- Ajouter les **revenus** des ménages (INSEE Filosofi) pour mesurer l'accessibilité réelle.
- Suivre la nouvelle remontée des taux depuis l'été 2026 (3,49 % en octobre 2026)
  avec les prochaines publications DVF.
        """
    )
