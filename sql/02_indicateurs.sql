-- =============================================================
-- 02_indicateurs.sql : premiers indicateurs de pilotage
-- =============================================================
USE WAREHOUSE WH_FRAUDE;
USE SCHEMA FRAUDE_PAIEMENTS.RAW;

-- 1. Vue d'ensemble : volume, montants et taux de fraude
SELECT
  COUNT(*)                                  AS nb_transactions,
  SUM(is_fraud)                             AS nb_fraudes,
  ROUND(100 * AVG(is_fraud), 3)             AS taux_fraude_pct,
  ROUND(SUM(amount) / 1e6, 1)               AS montant_total_millions,
  ROUND(SUM(IFF(is_fraud = 1, amount, 0)) / 1e6, 1) AS montant_fraude_millions
FROM TRANSACTIONS;

-- 2. Taux de fraude par type d'opération
SELECT
  type,
  COUNT(*)                       AS nb_transactions,
  SUM(is_fraud)                  AS nb_fraudes,
  ROUND(100 * AVG(is_fraud), 3)  AS taux_fraude_pct,
  ROUND(AVG(amount), 0)          AS montant_moyen
FROM TRANSACTIONS
GROUP BY type
ORDER BY nb_fraudes DESC;

-- 3. Fraude par heure de la journée (step modulo 24)
SELECT
  MOD(step, 24)                  AS heure,
  COUNT(*)                       AS nb_transactions,
  SUM(is_fraud)                  AS nb_fraudes,
  ROUND(100 * AVG(is_fraud), 3)  AS taux_fraude_pct
FROM TRANSACTIONS
GROUP BY heure
ORDER BY heure;

-- 4. Comptes vidés en une seule opération (signal typique de fraude)
SELECT
  IFF(oldbalance_orig > 0 AND newbalance_orig = 0 AND amount = oldbalance_orig,
      'compte vidé', 'autre')    AS profil,
  COUNT(*)                       AS nb_transactions,
  ROUND(100 * AVG(is_fraud), 2)  AS taux_fraude_pct
FROM TRANSACTIONS
WHERE type IN ('TRANSFER', 'CASH_OUT')
GROUP BY profil;

-- 5. Efficacité de la règle métier existante (is_flagged_fraud)
SELECT
  SUM(is_fraud)                                   AS fraudes_reelles,
  SUM(IFF(is_fraud = 1 AND is_flagged_fraud = 1, 1, 0)) AS fraudes_detectees_par_la_regle,
  ROUND(100 * SUM(IFF(is_fraud = 1 AND is_flagged_fraud = 1, 1, 0)) / SUM(is_fraud), 2) AS rappel_regle_pct
FROM TRANSACTIONS;

-- 6. Classement des comptes émetteurs les plus actifs (fonction de fenêtre)
SELECT name_orig, nb_tx, montant_total, rang
FROM (
  SELECT
    name_orig,
    COUNT(*)      AS nb_tx,
    SUM(amount)   AS montant_total,
    RANK() OVER (ORDER BY SUM(amount) DESC) AS rang
  FROM TRANSACTIONS
  GROUP BY name_orig
)
WHERE rang <= 10;
