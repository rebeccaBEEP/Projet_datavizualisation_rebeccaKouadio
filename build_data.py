"""Construit les tables nettoyées et agrégées à partir des fichiers DVF bruts."""

import re
from pathlib import Path

import pandas as pd

from utils.prep import build_tables, check_quality, clean_sales, load_raw

RACINE = Path(__file__).resolve().parent
RAW = RACINE / "data" / "raw"
OUT = RACINE / "data" / "processed"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fichiers = sorted(RAW.glob("ValeursFoncieres-*.txt"))
    if not fichiers:
        raise SystemExit(f"Aucun fichier ValeursFoncieres-*.txt dans {RAW}/")

    toutes_ventes, entonnoirs, controles = [], [], []

    # Un fichier à la fois pour limiter la mémoire.
    for f in fichiers:
        print(f"Traitement de {f.name}…")
        raw = load_raw(f)
        propre, entonnoir = clean_sales(raw, source=f.stem)

        annee = re.search(r"(\d{4})", f.stem)
        controles.append(check_quality(
            raw, propre, f,
            annee_attendue=int(annee.group(1)) if annee else None,
        ))
        entonnoirs.extend(entonnoir)
        toutes_ventes.append(propre)
        print(f"  {len(raw):>10,} lignes brutes -> {len(propre):>9,} ventes propres")
        del raw

    ventes = pd.concat(toutes_ventes, ignore_index=True)

    for nom, table in build_tables(ventes).items():
        table.to_parquet(OUT / f"{nom}.parquet", index=False)
        print(f"  {nom}.parquet : {len(table):,} lignes")

    pd.DataFrame(entonnoirs).to_parquet(OUT / "qualite_entonnoir.parquet", index=False)
    pd.DataFrame(controles).to_parquet(OUT / "qualite_controles.parquet", index=False)

    # Non utilisé par l'app (trop lourd).
    ventes.to_parquet(OUT / "ventes_propres.parquet", index=False)
    print(f"Terminé : {len(ventes):,} ventes propres au total.")


if __name__ == "__main__":
    main()
