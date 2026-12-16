"""Paramètres centralisés du projet : tables, variables, chemins et réglages."""
from pathlib import Path

# --- Snowflake ---------------------------------------------------------------
BASE = "FRAUDE_PAIEMENTS"
TABLE_TRANSACTIONS = f"{BASE}.RAW.TRANSACTIONS"
SCHEMA_ANALYTICS = f"{BASE}.ANALYTICS"
TABLE_FEATURES = f"{SCHEMA_ANALYTICS}.FEATURES_TRANSACTIONS"
ROLE = "ACCOUNTADMIN"
WAREHOUSE = "WH_FRAUDE"

# Types d'opération concernés par la fraude dans PaySim
TYPES_A_RISQUE = ("TRANSFER", "CASH_OUT")

# --- Échantillonnage et modèle ----------------------------------------------
TAUX_ECHANTILLON_NORMAL = 0.25          # part des transactions normales extraites
POIDS_NORMAL = 1 / TAUX_ECHANTILLON_NORMAL
TAILLE_TEST = 0.3
SEUIL = 0.5
GRAINE = 42

PARAMETRES_XGB = {
    "n_estimators": 300,
    "max_depth": 6,
    "learning_rate": 0.1,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "eval_metric": "aucpr",
    "tree_method": "hist",
    "n_jobs": -1,
    "random_state": GRAINE,
}

# --- Variables ---------------------------------------------------------------
VARIABLES = [
    "HEURE", "NUIT", "IS_TRANSFER", "AMOUNT",
    "OLDBALANCE_ORIG", "NEWBALANCE_ORIG", "OLDBALANCE_DEST", "NEWBALANCE_DEST",
    "ERREUR_SOLDE_ORIG", "ERREUR_SOLDE_DEST", "RATIO_MONTANT_SOLDE",
    "COMPTE_VIDE", "SOLDE_ORIG_NUL", "SOLDE_DEST_NUL",
    "NB_TX_DEST_AVANT", "MONTANT_MOYEN_DEST_AVANT",
]
# Variables qui reproduisent directement la façon dont PaySim génère ses fraudes
ARTEFACTS = ["COMPTE_VIDE", "ERREUR_SOLDE_ORIG", "NEWBALANCE_ORIG", "RATIO_MONTANT_SOLDE"]
VARIABLES_SANS_ARTEFACTS = [v for v in VARIABLES if v not in ARTEFACTS]

LIBELLES = {
    "HEURE": "heure de la transaction",
    "NUIT": "transaction de nuit (0 h - 6 h)",
    "IS_TRANSFER": "type virement (TRANSFER)",
    "AMOUNT": "montant",
    "OLDBALANCE_ORIG": "solde de l'émetteur avant",
    "NEWBALANCE_ORIG": "solde de l'émetteur après",
    "OLDBALANCE_DEST": "solde du destinataire avant",
    "NEWBALANCE_DEST": "solde du destinataire après",
    "ERREUR_SOLDE_ORIG": "incohérence du solde émetteur",
    "ERREUR_SOLDE_DEST": "incohérence du solde destinataire",
    "RATIO_MONTANT_SOLDE": "montant rapporté au solde",
    "COMPTE_VIDE": "compte vidé en une opération",
    "SOLDE_ORIG_NUL": "solde émetteur nul",
    "SOLDE_DEST_NUL": "soldes du destinataire nuls",
    "NB_TX_DEST_AVANT": "nombre de transactions déjà reçues par le destinataire",
    "MONTANT_MOYEN_DEST_AVANT": "montant moyen déjà reçu par le destinataire",
}

# --- Sorties -----------------------------------------------------------------
DOSSIER_RAPPORTS = Path("reports")
FICHIER_METRIQUES = DOSSIER_RAPPORTS / "metriques.json"
FICHIER_ALERTES = DOSSIER_RAPPORTS / "alertes_top20.csv"
FICHIER_ALERTES_EXPLIQUEES = DOSSIER_RAPPORTS / "alertes_expliquees.md"
NB_ALERTES = 20

# --- LLM (API compatible OpenAI, Groq par défaut) ----------------------------
LLM_BASE_URL_DEFAUT = "https://api.groq.com/openai/v1"
LLM_MODELE_DEFAUT = "openai/gpt-oss-120b"
NB_ALERTES_A_EXPLIQUER = 10

# Sélection variée d'alertes pour l'étape LLM
FICHIER_ALERTES_VARIEES = DOSSIER_RAPPORTS / "alertes_variees.csv"
