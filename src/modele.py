"""Entraînement et évaluation du modèle XGBoost."""
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import (average_precision_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score)

from src.config import PARAMETRES_XGB, SEUIL


def entrainer(train: pd.DataFrame, variables: list[str]) -> xgb.XGBClassifier:
    """Entraîne un XGBoost en compensant le déséquilibre des classes."""
    n_pos = (train["IS_FRAUD"] == 1).sum()
    n_neg = (train["IS_FRAUD"] == 0).sum()
    modele = xgb.XGBClassifier(scale_pos_weight=n_neg / n_pos, **PARAMETRES_XGB)
    modele.fit(train[variables], train["IS_FRAUD"])
    return modele


def evaluer(modele, test: pd.DataFrame, variables: list[str]) -> dict:
    """Métriques pondérées (proportion réelle de fraudes) sur le jeu de test."""
    y, w = test["IS_FRAUD"], test["POIDS"]
    score = modele.predict_proba(test[variables])[:, 1]
    pred = (score >= SEUIL).astype(int)

    precision, rappel, seuils = precision_recall_curve(y, score, sample_weight=w)
    f1 = 2 * precision * rappel / np.clip(precision + rappel, 1e-12, None)
    i = int(np.nanargmax(f1[:-1]))

    return {
        "metriques": {
            "pr_auc": round(float(average_precision_score(y, score, sample_weight=w)), 4),
            "roc_auc": round(float(roc_auc_score(y, score, sample_weight=w)), 4),
            "precision_seuil_0.5": round(float(precision_score(y, pred, sample_weight=w)), 4),
            "rappel_seuil_0.5": round(float(recall_score(y, pred, sample_weight=w)), 4),
            "meilleur_seuil_f1": round(float(seuils[i]), 4),
            "precision_meilleur_seuil": round(float(precision[i]), 4),
            "rappel_meilleur_seuil": round(float(rappel[i]), 4),
        },
        "courbe_pr": (precision, rappel),
    }
