"""Sélection des transactions les plus suspectes et de leurs principaux facteurs."""
import numpy as np
import pandas as pd
import xgboost as xgb

from src.config import LIBELLES, NB_ALERTES

COLONNES_ALERTES = [
    "STEP", "TYPE", "AMOUNT", "NAME_ORIG", "NAME_DEST",
    "OLDBALANCE_ORIG", "NEWBALANCE_ORIG", "OLDBALANCE_DEST", "NEWBALANCE_DEST",
    "HEURE", "NB_TX_DEST_AVANT", "SCORE_FRAUDE", "IS_FRAUD",
]


def principaux_facteurs(modele, X: pd.DataFrame, variables: list[str], n: int = 3) -> list[str]:
    """Les n variables qui poussent le plus le score vers la fraude (valeurs SHAP)."""
    contributions = modele.get_booster().predict(
        xgb.DMatrix(X[variables]), pred_contribs=True)[:, :-1]  # dernière colonne = biais
    facteurs = []
    for ligne in contributions:
        ordre = np.argsort(ligne)[::-1][:n]
        facteurs.append(" ; ".join(LIBELLES[variables[j]] for j in ordre if ligne[j] > 0))
    return facteurs


def top_alertes(modele, test: pd.DataFrame, variables: list[str],
                n: int = NB_ALERTES) -> pd.DataFrame:
    """Les n transactions au score le plus élevé, avec leurs principaux facteurs."""
    score = modele.predict_proba(test[variables])[:, 1]
    top = test.assign(SCORE_FRAUDE=score).nlargest(n, "SCORE_FRAUDE")
    sortie = top[COLONNES_ALERTES].copy()
    sortie["SCORE_FRAUDE"] = sortie["SCORE_FRAUDE"].round(4)
    sortie["PRINCIPAUX_FACTEURS"] = principaux_facteurs(modele, top, variables)
    return sortie


def alertes_variees(modele, test: pd.DataFrame, variables: list[str],
                    n_certaines: int = 4, n_intermediaires: int = 3,
                    n_fausses: int = 3) -> pd.DataFrame:
    """Échantillon d'alertes contrasté pour l'étape LLM :
    fraudes au score maximal, fraudes au score intermédiaire et fausses alertes."""
    from src.config import GRAINE

    t = test.assign(SCORE_FRAUDE=modele.predict_proba(test[variables])[:, 1])
    fraudes = t[t["IS_FRAUD"] == 1]
    certaines = fraudes.nlargest(n_certaines, "SCORE_FRAUDE")
    zone_grise = fraudes[fraudes["SCORE_FRAUDE"].between(0.5, 0.95)]
    intermediaires = zone_grise.sample(min(n_intermediaires, len(zone_grise)),
                                       random_state=GRAINE)
    fausses = t[t["IS_FRAUD"] == 0].nlargest(n_fausses, "SCORE_FRAUDE")

    selection = pd.concat([certaines, intermediaires, fausses])
    sortie = selection[COLONNES_ALERTES].copy()
    sortie["SCORE_FRAUDE"] = sortie["SCORE_FRAUDE"].round(4)
    sortie["PRINCIPAUX_FACTEURS"] = principaux_facteurs(modele, selection, variables)
    return sortie
