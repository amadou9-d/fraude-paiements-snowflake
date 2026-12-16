"""
Point d'entrée du pipeline de détection de fraude.

Usage (depuis la racine du projet) :
    python -m src.main                  # toutes les étapes
    python -m src.main --etape features # variables Snowpark uniquement
    python -m src.main --etape modele   # entraînement + évaluation + alertes
    python -m src.main --etape llm      # explication des alertes
"""
import argparse
import json

import pandas as pd

from src import config
from src.alertes import alertes_variees, top_alertes
from src.donnees import charger_echantillon, decouper, preparer
from src.explication_llm import expliquer_alertes
from src.modele import entrainer, evaluer
from src.visualisation import courbe_precision_rappel, importance_variables


def etape_features():
    from src.connexion import get_session
    from src.features import creer_table_features

    print("[1/3] Préparation des variables dans Snowflake (Snowpark)")
    session = get_session()
    try:
        resume = creer_table_features(session)
    finally:
        session.close()
    print(f"  {config.TABLE_FEATURES} : {resume['lignes']:,} lignes, "
          f"{resume['fraudes']:,} fraudes ({resume['taux_fraude_pct']} %)".replace(",", " "))


def etape_modele(df: pd.DataFrame | None = None):
    print("[2/3] Entraînement et évaluation des modèles")
    if df is None:
        from src.connexion import get_session
        session = get_session()
        try:
            df = charger_echantillon(session)
        finally:
            session.close()

    train, test = decouper(preparer(df))
    print(f"  Apprentissage : {len(train):,} lignes | Test : {len(test):,} lignes".replace(",", " "))

    configurations = {
        "Modèle complet": config.VARIABLES,
        "Modèle sans artefacts": config.VARIABLES_SANS_ARTEFACTS,
    }
    modeles = {nom: entrainer(train, v) for nom, v in configurations.items()}
    evaluations = {nom: evaluer(modeles[nom], test, v) for nom, v in configurations.items()}

    # Métriques
    config.DOSSIER_RAPPORTS.mkdir(parents=True, exist_ok=True)
    metriques = {nom: ev["metriques"] for nom, ev in evaluations.items()}
    config.FICHIER_METRIQUES.write_text(json.dumps(metriques, indent=2, ensure_ascii=False),
                                        encoding="utf-8")
    print("\n" + pd.DataFrame(metriques).to_string() + "\n")

    # Graphiques
    courbe_precision_rappel(evaluations, config.DOSSIER_RAPPORTS / "courbe_precision_rappel.png")
    for nom, variables in configurations.items():
        suffixe = "complet" if nom == "Modèle complet" else "sans_artefacts"
        importance_variables(modeles[nom], variables, f"Variables les plus utiles – {nom}",
                             config.DOSSIER_RAPPORTS / f"importance_{suffixe}.png")

    # Alertes (modèle sans artefacts, le plus réaliste)
    alertes = top_alertes(modeles["Modèle sans artefacts"], test, config.VARIABLES_SANS_ARTEFACTS)
    alertes.to_csv(config.FICHIER_ALERTES, index=False, encoding="utf-8")
    variees = alertes_variees(modeles["Modèle sans artefacts"], test, config.VARIABLES_SANS_ARTEFACTS)
    variees.to_csv(config.FICHIER_ALERTES_VARIEES, index=False, encoding="utf-8")
    print(f"  Sorties enregistrées dans {config.DOSSIER_RAPPORTS.resolve()}")


def etape_llm():
    print("[3/3] Explication des alertes")
    alertes = pd.read_csv(config.FICHIER_ALERTES_VARIEES)
    document = expliquer_alertes(alertes)
    config.FICHIER_ALERTES_EXPLIQUEES.write_text(document, encoding="utf-8")
    print(f"  Fichier créé : {config.FICHIER_ALERTES_EXPLIQUEES.resolve()}")


ETAPES = {"features": etape_features, "modele": etape_modele, "llm": etape_llm}


def main():
    parser = argparse.ArgumentParser(description="Pipeline de détection de fraude PaySim")
    parser.add_argument("--etape", choices=[*ETAPES, "tout"], default="tout",
                        help="étape à exécuter (par défaut : tout le pipeline)")
    args = parser.parse_args()

    etapes = ETAPES.values() if args.etape == "tout" else [ETAPES[args.etape]]
    for etape in etapes:
        etape()


if __name__ == "__main__":
    main()

