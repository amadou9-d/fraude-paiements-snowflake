"""Graphiques des résultats du modèle."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.config import LIBELLES


def courbe_precision_rappel(evaluations: dict, chemin: Path):
    """Courbe précision-rappel de chaque modèle sur le jeu de test."""
    fig, ax = plt.subplots(figsize=(7, 5))
    for nom, ev in evaluations.items():
        precision, rappel = ev["courbe_pr"]
        ax.plot(rappel, precision, label=f"{nom} (PR-AUC = {ev['metriques']['pr_auc']:.3f})")
    ax.set_xlabel("Rappel (part des fraudes détectées)")
    ax.set_ylabel("Précision (part des alertes justifiées)")
    ax.set_title("Courbe précision-rappel sur le jeu de test")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.grid(alpha=0.3)
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(chemin, dpi=150)
    plt.close(fig)


def importance_variables(modele, variables: list[str], titre: str, chemin: Path):
    """Les 10 variables les plus utiles au modèle (importance par gain)."""
    gain = modele.get_booster().get_score(importance_type="gain")
    serie = (pd.Series({LIBELLES[v]: gain.get(v, 0.0) for v in variables})
             .sort_values().tail(10))
    serie = serie / serie.sum()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(serie.index, serie.values, color="#2f6db3")
    ax.set_xlabel("Part de l'importance (gain)")
    ax.set_title(titre)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(chemin, dpi=150)
    plt.close(fig)
