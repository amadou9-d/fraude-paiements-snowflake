-- 01_setup.sql : mise en place de Snowflake et chargement des données PaySim

-- On se place en administrateur pour créer l'infrastructure
USE ROLE ACCOUNTADMIN;



-- Base de données et schéma

-- Base de données du projet
CREATE DATABASE IF NOT EXISTS FRAUDE_PAIEMENTS;

-- Schéma RAW : données brutes, telles que chargées depuis S3
CREATE SCHEMA IF NOT EXISTS FRAUDE_PAIEMENTS.RAW;

-- Entrepôt de calcul (warehouse)

CREATE WAREHOUSE IF NOT EXISTS WH_FRAUDE
  WAREHOUSE_SIZE = 'XSMALL'        -- la plus petite taille, suffisante pour le projet
  AUTO_SUSPEND = 60                -- mise en pause après 60 s d'inactivité (économise les crédits)
  AUTO_RESUME = TRUE               -- redémarre automatiquement à la prochaine requête
  INITIALLY_SUSPENDED = TRUE;      -- créé en pause, ne consomme rien tant qu'il n'est pas utilisé



-- Format de fichier CSV

CREATE OR REPLACE FILE FORMAT FRAUDE_PAIEMENTS.RAW.FF_CSV_PAYSIM
  TYPE = CSV
  SKIP_HEADER = 1                       -- ignore la ligne d'en-tête
  FIELD_OPTIONALLY_ENCLOSED_BY = '"';   -- gère les valeurs entre guillemets



-- Table des transactions brutes (colonnes du jeu PaySim)

CREATE OR REPLACE TABLE FRAUDE_PAIEMENTS.RAW.TRANSACTIONS (
  step             INTEGER,        -- heure de la simulation (1 step = 1 heure, 744 = 30 jours)
  type             VARCHAR,        -- type d'opération : PAYMENT, TRANSFER, CASH_OUT, CASH_IN, DEBIT
  amount           NUMBER(18,2),   -- montant de la transaction
  name_orig        VARCHAR,        -- compte émetteur
  oldbalance_orig  NUMBER(18,2),   -- solde de l'émetteur avant la transaction
  newbalance_orig  NUMBER(18,2),   -- solde de l'émetteur après la transaction
  name_dest        VARCHAR,        -- compte destinataire
  oldbalance_dest  NUMBER(18,2),   -- solde du destinataire avant
  newbalance_dest  NUMBER(18,2),   -- solde du destinataire après
  is_fraud         INTEGER,        -- 1 = transaction frauduleuse
  is_flagged_fraud INTEGER         -- 1 = bloquée par la règle métier existante
);



-- Stage : connexion entre Snowflake et le bucket S3
-- Clés d'un utilisateur IAM dédié, en lecture seule sur le dossier paysim/
-- (politique aws/s3_read_policy.json). Les vraies clés ne sont jamais
-- versionnées sur GitHub et sont supprimées après le chargement.

CREATE OR REPLACE STAGE FRAUDE_PAIEMENTS.RAW.STG_S3_PAYSIM
  URL = 's3://paysim-amadou9d/paysim/'
  FILE_FORMAT = FRAUDE_PAIEMENTS.RAW.FF_CSV_PAYSIM
  CREDENTIALS = (
    AWS_KEY_ID = '<AWS_KEY_ID>'
    AWS_SECRET_KEY = '<AWS_SECRET_KEY>'
  );

-- Vérification : Snowflake doit voir le fichier CSV dans le bucket
LIST @FRAUDE_PAIEMENTS.RAW.STG_S3_PAYSIM;



-- Chargement des données S3 dans la table

COPY INTO FRAUDE_PAIEMENTS.RAW.TRANSACTIONS
  FROM @FRAUDE_PAIEMENTS.RAW.STG_S3_PAYSIM
  ON_ERROR = 'ABORT_STATEMENT';   -- arrête tout à la première erreur, pour ne rien charger à moitié



-- Contrôle du chargement : 6 362 620 lignes attendues

SELECT COUNT(*) AS nb_lignes
FROM FRAUDE_PAIEMENTS.RAW.TRANSACTIONS;