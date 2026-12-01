"""Qualité des données : comment les chiffres ont été construits."""

import streamlit as st

from utils.viz import entonnoir, fmt


def render(tables):
    st.header("3. Qualité des données et limites")

    ent = tables["qualite_entonnoir"]
    ctrl = tables["qualite_controles"]

    def total(prefixe):
        return ent.loc[ent["etape"].str.startswith(prefixe), "n"].sum()

    brutes, lignes_ventes = total("1."), total("3.")
    ventes, finales = total("4."), total("7.")

    st.markdown(
        f"Les fichiers bruts contiennent **{fmt(brutes)} lignes**, mais une vente occupe en "
        f"moyenne **{fmt(lignes_ventes / ventes, decimales=1)} lignes** "
        "(un appartement + sa cave + son parking…), "
        "et le prix total est **répété sur chaque ligne**. Sans regroupement, certains prix "
        f"seraient comptés plusieurs fois. Après nettoyage, l'analyse repose sur "
        f"**{fmt(finales)} ventes**."
    )

    col1, col2 = st.columns([3, 2])
    with col1:
        choix = st.selectbox("Fichier", ["Tous les fichiers"] + sorted(ent["source"].unique()))
        data = ent if choix == "Tous les fichiers" else ent[ent["source"] == choix]
        data = data.groupby("etape", as_index=False)["n"].sum().sort_values("etape")
        st.plotly_chart(entonnoir(data, "Entonnoir de nettoyage"), width="stretch")
        st.caption("Description : nombre de lignes (étapes 1 à 3) puis de ventes (étapes 4 à 7) "
                   "restant après chaque règle de nettoyage.")
    with col2:
        st.markdown("**Les règles appliquées**")
        st.markdown(
            """
1. Toutes les lignes des fichiers DVF.
2. Uniquement les ventes classiques : exclusion des ventes sur plan (VEFA), échanges,
   adjudications, expropriations, terrains à bâtir.
3. Prix renseigné.
4. Regroupement des lignes d'une même vente (date + prix + commune + n° de disposition).
5. Ventes d'**exactement un** logement, sans local commercial
   (les ventes de plusieurs logements ne permettent pas de répartir le prix).
6. Surface entre 9 et 1 000 m².
7. Prix entre 300 et 30 000 €/m² (cessions symboliques à 1 €, erreurs, ventes en bloc).
            """
        )

    st.markdown("**Contrôles de validation par fichier**")
    vue = ctrl.rename(columns={
        "source": "Fichier", "lignes_brutes": "Lignes brutes",
        "doublons_exacts": "Doublons exacts", "prix_manquants_pct": "Prix manquants (%)",
        "surface_manquante_pct": "Surface manquante (%)", "date_min": "1ʳᵉ date",
        "date_max": "Dernière date", "dates_hors_annee": "Dates hors période",
    })
    st.dataframe(vue, hide_index=True, width="stretch")
    st.caption(
        "Les doublons exacts ne sont pas des erreurs : deux parkings identiques vendus ensemble "
        "produisent deux lignes identiques (l'identifiant du local n'est pas publié). "
        "Ils sont absorbés par le regroupement des ventes (règle 4)."
    )

    with st.expander("⚠️ Limites et biais connus", expanded=True):
        st.markdown(
            """
- **Couverture** : Bas-Rhin, Haut-Rhin, Moselle (Livre foncier) et Mayotte ne sont pas dans DVF.
  Le 1ᵉʳ semestre 2021 n'est plus publié : la série commence en juillet 2021.
- **Ventes exclues** : environ 17 % des ventes de logements concernent plusieurs logements
  ou un local commercial. L'analyse représente surtout les **achats de particuliers**.
- **Marché de l'ancien uniquement** : le neuf (VEFA) suit une autre logique de prix.
- **Délais d'enregistrement** : les derniers mois peuvent être légèrement sous-estimés.
- **Médianes** : robustes aux valeurs extrêmes, mais sensibles à la composition des
  biens vendus. Les moyennes de médianes mensuelles (indicateurs du haut) sont des approximations.
- **Prix nominaux**, sans correction de l'inflation.
- **Causalité** : les évolutions coïncident avec la hausse des taux, sans que les données
  ne permettent de prouver un lien de cause à effet.
- **Éthique** : les données DVF sont publiques mais leurs conditions d'utilisation interdisent
  de ré-identifier les personnes. Le dashboard n'affiche que des **agrégats**
  (départements, communes avec au moins 30 ventes), jamais de vente individuelle.
            """
        )
