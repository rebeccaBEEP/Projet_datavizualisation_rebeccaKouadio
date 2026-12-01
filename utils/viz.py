"""Graphiques du dashboard."""

import pandas as pd
import plotly.express as px

COULEURS_TYPE = {"Appartement": "#257de0", "Maison": "#f47230"}

# Prix et surfaces.
ECHELLE_SEQUENTIELLE = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]

# Évolutions : rouge = baisse, bleu = hausse.
ECHELLE_DIVERGENTE = ["#b3191c", "#ec4647", "#f4a5a5", "#efefef",
                      "#9dc8f7", "#338ced", "#0e3d7e"]

SOURCE = "Source : DVF (DGFiP), data.gouv.fr — ventes d'un seul logement, marché de l'ancien"


def fmt(valeur, unite="", decimales=0):
    """Format français : 12 345 €, 3,24 %."""
    texte = f"{valeur:,.{decimales}f}".replace(",", " ").replace(".", ",")
    return texte + (f" {unite}" if unite else "")


def _style(fig, hauteur=550):
    fig.update_layout(
        height=hauteur,
        separators=", ",                 # virgule décimale, espace des milliers
        margin=dict(l=10, r=10, t=70, b=90),
        font=dict(size=13),
        title_font=dict(size=17),
    )
    fig.add_annotation(
        text=SOURCE, showarrow=False, xref="paper", yref="paper",
        x=0, y=0, yshift=-75, xanchor="left", yanchor="top", font=dict(size=10, color="#666666"),
    )
    return fig


def carte_departements(df, colonne, geojson, titre, libelle,
                       divergente=False, hover=None):
    """Carte des départements métropolitains."""
    if divergente:
        borne = df[colonne].abs().max()
        options = dict(color_continuous_scale=ECHELLE_DIVERGENTE,
                       range_color=(-borne, borne))
    else:
        options = dict(color_continuous_scale=ECHELLE_SEQUENTIELLE)

    fig = px.choropleth(
        df, geojson=geojson, locations="departement",
        featureidkey="properties.code", color=colonne,
        hover_name="nom" if "nom" in df.columns else None,
        hover_data=hover, labels={colonne: libelle}, title=titre,
        **options,
    )
    fig.update_geos(fitbounds="locations", visible=False)
    return _style(fig, hauteur=600)


def barres_classement(df, x, y, titre, libelle_x, couleur="#257de0",
                      texte=None, hover=None, plus_grand_en_haut=True):
    """Classement en barres horizontales."""
    # Plotly dessine la première ligne en bas.
    df = df.sort_values(x, ascending=plus_grand_en_haut)
    fig = px.bar(
        df, x=x, y=y, orientation="h", title=titre, text=texte,
        labels={x: libelle_x, y: ""}, hover_data=hover,
    )
    fig.update_traces(marker_color=couleur, textposition="outside",
                      cliponaxis=False)
    fig.update_layout(bargap=0.25)
    return _style(fig, hauteur=max(350, 32 * len(df) + 120))


DEBUT_HAUSSE_TAUX, FIN_HAUSSE_TAUX = "2022-07-01", "2023-09-30"


def courbe_temps(df, y, titre, libelle, zero=False):
    """Courbe mensuelle par type de bien, avec la période de hausse des taux."""
    fig = px.line(
        df, x="mois", y=y, color="type", color_discrete_map=COULEURS_TYPE,
        title=titre,
        labels={"mois": "Mois", y: libelle, "type": "Type de bien"},
    )
    fig.update_traces(line=dict(width=2.5),
                      hovertemplate="%{y:,.0f}<extra>%{fullData.name}</extra>")
    fig.update_layout(hovermode="x unified")

    # Bande tracée seulement si elle chevauche la période affichée.
    x_min, x_max = df["mois"].min(), df["mois"].max()
    debut = max(pd.Timestamp(DEBUT_HAUSSE_TAUX), x_min)
    fin = min(pd.Timestamp(FIN_HAUSSE_TAUX), x_max)
    if debut < fin:
        fig.add_vrect(
            x0=debut, x1=fin, fillcolor="grey", opacity=0.15, line_width=0,
            annotation_text="Hausse des taux BCE", annotation_position="top left",
        )
    if zero:
        fig.update_yaxes(rangemode="tozero")
    return _style(fig, hauteur=430)


def entonnoir(df, titre):
    """Entonnoir de nettoyage."""
    fig = px.funnel(df, x="n", y="etape", title=titre,
                    labels={"n": "Lignes / ventes restantes", "etape": ""})
    fig.update_traces(marker_color="#257de0", texttemplate="%{value:,.0f}",
                      textinfo="value")
    return _style(fig, hauteur=480)


def nuage(df, x, y, titre, libelle_x, libelle_y, hover_name="nom"):
    """Nuage de points."""
    fig = px.scatter(df, x=x, y=y, hover_name=hover_name, title=titre,
                     labels={x: libelle_x, y: libelle_y})
    fig.update_traces(marker=dict(size=9, color="#257de0",
                                  line=dict(width=1, color="white")))
    fig.add_hline(y=0, line_dash="dot", line_color="#666666")
    return _style(fig, hauteur=480)
