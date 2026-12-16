
-- premiers indicateurs de pilotage sur PaySim

-- Rôle et entrepôt de calcul
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE WH_FRAUDE;


-- -------------------------------------------------------------
-- Vue d'ensemble
-- Volume de transactions, nombre et taux de fraude, montants en jeu

SELECT
  COUNT(*)                                          AS nb_transactions,
  SUM(is_fraud)                                     AS nb_fraudes,
  ROUND(100 * AVG(is_fraud), 3)                     AS taux_fraude_pct,        -- part des transactions frauduleuses
  ROUND(SUM(amount) / 1e6, 1)                       AS montant_total_millions,
  ROUND(SUM(IFF(is_fraud = 1, amount, 0)) / 1e6, 1) AS montant_fraude_millions -- montant détourné
FROM FRAUDE_PAIEMENTS.RAW.TRANSACTIONS;



-- Fraude par type d'opération
-- Quels types (virement, retrait, paiement...) sont touchés par la fraude ?

SELECT
  type,
  COUNT(*)                      AS nb_transactions,
  SUM(is_fraud)                 AS nb_fraudes,
  ROUND(100 * AVG(is_fraud), 3) AS taux_fraude_pct,
  ROUND(AVG(amount), 0)         AS montant_moyen
FROM FRAUDE_PAIEMENTS.RAW.TRANSACTIONS
GROUP BY type
ORDER BY nb_fraudes DESC;


-- Fraude par heure de la journée
-- 1 step = 1 heure de simulation, donc step modulo 24 = heure de la journée

SELECT
  MOD(step, 24)                 AS heure,
  COUNT(*)                      AS nb_transactions,
  SUM(is_fraud)                 AS nb_fraudes,
  ROUND(100 * AVG(is_fraud), 3) AS taux_fraude_pct
FROM FRAUDE_PAIEMENTS.RAW.TRANSACTIONS
GROUP BY heure
ORDER BY heure;


-- -------------------------------------------------------------
-- Comptes vidés en une seule opération
-- Signal typique de prise de contrôle de compte :
-- le montant transféré est égal à tout le solde, qui tombe à zéro
-- -------------------------------------------------------------
SELECT
  IFF(oldbalance_orig > 0 AND newbalance_orig = 0 AND amount = oldbalance_orig,
      'compte vidé', 'autre')   AS profil,
  COUNT(*)                      AS nb_transactions,
  ROUND(100 * AVG(is_fraud), 2) AS taux_fraude_pct
FROM FRAUDE_PAIEMENTS.RAW.TRANSACTIONS
WHERE type IN ('TRANSFER', 'CASH_OUT')   -- les seuls types concernés par la fraude
GROUP BY profil;



-- Efficacité de la règle métier existante
-- is_flagged_fraud = règle actuelle (bloque les virements de plus de 200 000)
-- Quelle part des vraies fraudes détecte-t-elle ? (= son rappel)
SELECT
  SUM(is_fraud)                                          AS fraudes_reelles,
  SUM(IFF(is_fraud = 1 AND is_flagged_fraud = 1, 1, 0))  AS fraudes_detectees_par_la_regle,
  ROUND(100 * SUM(IFF(is_fraud = 1 AND is_flagged_fraud = 1, 1, 0))
        / SUM(is_fraud), 2)                              AS rappel_regle_pct
FROM FRAUDE_PAIEMENTS.RAW.TRANSACTIONS;



-- Top 10 des comptes émetteurs par montant total

SELECT name_orig, nb_tx, montant_total, rang
FROM (
  SELECT
    name_orig,
    COUNT(*)                                 AS nb_tx,
    SUM(amount)                              AS montant_total,
    RANK() OVER (ORDER BY SUM(amount) DESC)  AS rang
  FROM FRAUDE_PAIEMENTS.RAW.TRANSACTIONS
  GROUP BY name_orig
)
WHERE rang <= 10;