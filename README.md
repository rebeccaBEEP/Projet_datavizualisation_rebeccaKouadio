# Immobilier : acheter après la hausse des taux

Analyse des ventes immobilières en France (DVF, juillet 2021 – juin 2026) et dashboard Streamlit.

**Question :** depuis la hausse des taux, le marché s'est-il retourné, et où un primo-accédant peut-il encore acheter ?

- **Étude A** : évolution des ventes et des prix.
- **Étude B** : prix par département, évolution depuis 2022, budget d'achat selon le taux et surface achetable.

## Installation

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Utilisation

1. Placer les fichiers `ValeursFoncieres-*.txt` ([data.gouv.fr](https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/)) dans `data/raw/`.
2. Construire les tables : `python build_data.py`
3. Lancer le dashboard : `streamlit run app.py`

## Structure

```
app.py               dashboard
build_data.py        nettoyage et agrégation -> data/processed/
utils/               chargement, nettoyage, calculs, graphiques
sections/            sections du dashboard
notebooks/           01 : exploration et étude A, 02 : étude B
data/raw/            fichiers DVF bruts
data/processed/      tables générées
data/geo/            contours des départements
```

## Nettoyage

- Ventes classiques uniquement (pas de VEFA, échanges, adjudications), prix renseigné.
- Regroupement des lignes d'une même vente (date, prix, commune, n° de disposition).
- Ventes d'un seul appartement ou d'une seule maison, sans local commercial.
- Surface entre 9 et 1 000 m², prix entre 300 et 30 000 €/m².

Résultat : 3,76 millions de ventes sur 20 millions de lignes.

## Limites

- Alsace-Moselle et Mayotte absents de DVF.
- Prix nominaux, sans correction de l'inflation.
- Médianes sensibles à la composition des biens vendus.
- Simulation de crédit simplifiée : hors assurance, sans prise en compte des revenus.

## Sources

- DVF, DGFiP : data.gouv.fr, Licence Ouverte 2.0
- Taux de crédit : Observatoire Crédit Logement/CSA
