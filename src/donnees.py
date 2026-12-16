"""Extraction de l'échantillon depuis Snowflake et préparation pour le modèle."""
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.config import (GRAINE, POIDS_NORMAL, TABLE_FEATURES, TAILLE_TEST,
                        TAUX_ECHANTILLON_NORMAL, VARIABLES)


def charger_echantillon(session) -> pd.DataFrame:
    """Toutes les fraudes + un échantillon reproductible des transactions normales."""
    pct = int(TAUX_ECHANTILLON_NORMAL * 100)
    requete = f"""
        SELECT *
        FROM {TABLE_FEATURES}
        WHERE IS_FRAUD = 1
           OR MOD(ABS(HASH(NAME_ORIG, STEP)), 100) < {pct}
    """
    return session.sql(requete).to_pandas()


def preparer(df: pd.DataFrame) -> pd.DataFrame:
    """Typage des colonnes et poids (une normale échantillonnée compte pour 1 / taux)."""
    df = df.copy()
    df[VARIABLES] = df[VARIABLES].astype(float)
    df["IS_FRAUD"] = df["IS_FRAUD"].astype(int)
    df["POIDS"] = np.where(df["IS_FRAUD"] == 1, 1.0, POIDS_NORMAL)
    return df


def decouper(df: pd.DataFrame):
    """Découpage apprentissage / test stratifié sur la variable cible."""
    return train_test_split(df, test_size=TAILLE_TEST, stratify=df["IS_FRAUD"],
                            random_state=GRAINE)
