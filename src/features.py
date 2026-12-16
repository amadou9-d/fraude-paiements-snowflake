"""
Préparation des variables avec Snowpark.

Les calculs s'exécutent dans Snowflake (Snowpark traduit le Python en SQL) :
une ligne par transaction TRANSFER ou CASH_OUT, enregistrée dans
ANALYTICS.FEATURES_TRANSACTIONS.
"""
from src.config import SCHEMA_ANALYTICS, TABLE_FEATURES, TABLE_TRANSACTIONS, TYPES_A_RISQUE


def construire_features(session):
    """Renvoie un DataFrame Snowpark avec les variables du modèle (non exécuté)."""
    from snowflake.snowpark import Window
    from snowflake.snowpark import functions as F

    tx = session.table(TABLE_TRANSACTIONS).filter(F.col("TYPE").isin(*TYPES_A_RISQUE))

    # Historique du destinataire AVANT la transaction : pas de fuite du futur
    historique_dest = (
        Window.partition_by("NAME_DEST")
        .order_by("STEP")
        .rows_between(Window.UNBOUNDED_PRECEDING, -1)
    )

    return (
        tx
        # Temps
        .with_column("HEURE", F.col("STEP") % 24)
        .with_column("NUIT", F.iff(F.col("HEURE").between(0, 6), 1, 0))
        # Type d'opération
        .with_column("IS_TRANSFER", F.iff(F.col("TYPE") == "TRANSFER", 1, 0))
        # Cohérence des soldes : écart entre solde attendu et solde observé
        .with_column("ERREUR_SOLDE_ORIG",
                     F.col("NEWBALANCE_ORIG") + F.col("AMOUNT") - F.col("OLDBALANCE_ORIG"))
        .with_column("ERREUR_SOLDE_DEST",
                     F.col("OLDBALANCE_DEST") + F.col("AMOUNT") - F.col("NEWBALANCE_DEST"))
        # Poids du montant par rapport au solde disponible
        .with_column("RATIO_MONTANT_SOLDE",
                     F.iff(F.col("OLDBALANCE_ORIG") > 0,
                           F.col("AMOUNT") / F.col("OLDBALANCE_ORIG"), F.lit(None)))
        # Signaux binaires
        .with_column("COMPTE_VIDE",
                     F.iff((F.col("OLDBALANCE_ORIG") > 0)
                           & (F.col("NEWBALANCE_ORIG") == 0)
                           & (F.col("AMOUNT") == F.col("OLDBALANCE_ORIG")), 1, 0))
        .with_column("SOLDE_ORIG_NUL", F.iff(F.col("OLDBALANCE_ORIG") == 0, 1, 0))
        .with_column("SOLDE_DEST_NUL",
                     F.iff((F.col("OLDBALANCE_DEST") == 0) & (F.col("NEWBALANCE_DEST") == 0), 1, 0))
        # Historique du destinataire (fonctions de fenêtre)
        .with_column("NB_TX_DEST_AVANT", F.count(F.lit(1)).over(historique_dest))
        .with_column("MONTANT_MOYEN_DEST_AVANT",
                     F.coalesce(F.avg("AMOUNT").over(historique_dest), F.lit(0)))
        .select(
            "STEP", "HEURE", "NUIT", "TYPE", "IS_TRANSFER", "AMOUNT",
            "NAME_ORIG", "NAME_DEST",
            "OLDBALANCE_ORIG", "NEWBALANCE_ORIG", "OLDBALANCE_DEST", "NEWBALANCE_DEST",
            "ERREUR_SOLDE_ORIG", "ERREUR_SOLDE_DEST", "RATIO_MONTANT_SOLDE",
            "COMPTE_VIDE", "SOLDE_ORIG_NUL", "SOLDE_DEST_NUL",
            "NB_TX_DEST_AVANT", "MONTANT_MOYEN_DEST_AVANT",
            "IS_FRAUD",
        )
    )


def creer_table_features(session) -> dict:
    """Calcule les variables dans Snowflake et les enregistre dans TABLE_FEATURES."""
    session.sql(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA_ANALYTICS}").collect()
    construire_features(session).write.mode("overwrite").save_as_table(TABLE_FEATURES)

    resume = session.sql(f"""
        SELECT COUNT(*) AS nb_lignes,
               SUM(is_fraud) AS nb_fraudes,
               ROUND(100 * AVG(is_fraud), 3) AS taux_fraude_pct
        FROM {TABLE_FEATURES}
    """).collect()[0]
    return {"lignes": resume["NB_LIGNES"], "fraudes": resume["NB_FRAUDES"],
            "taux_fraude_pct": resume["TAUX_FRAUDE_PCT"]}
