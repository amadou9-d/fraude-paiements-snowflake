-- =============================================================
-- 01_setup.sql : environnement Snowflake + chargement depuis Amazon S3
-- À exécuter dans une feuille de calcul Snowsight, partie par partie
-- =============================================================

-- -------------------------------------------------------------
-- PARTIE A : entrepôt, base et table
-- -------------------------------------------------------------
USE ROLE ACCOUNTADMIN;   -- nécessaire pour créer la storage integration

CREATE WAREHOUSE IF NOT EXISTS WH_FRAUDE
  WAREHOUSE_SIZE = 'XSMALL'
  AUTO_SUSPEND = 60
  AUTO_RESUME = TRUE;

CREATE DATABASE IF NOT EXISTS FRAUDE_PAIEMENTS;
CREATE SCHEMA IF NOT EXISTS FRAUDE_PAIEMENTS.RAW;
CREATE SCHEMA IF NOT EXISTS FRAUDE_PAIEMENTS.ANALYTICS;

USE WAREHOUSE WH_FRAUDE;
USE SCHEMA FRAUDE_PAIEMENTS.RAW;

CREATE OR REPLACE FILE FORMAT FF_CSV_PAYSIM
  TYPE = CSV
  SKIP_HEADER = 1
  FIELD_OPTIONALLY_ENCLOSED_BY = '"';

CREATE OR REPLACE TABLE TRANSACTIONS (
  step             INTEGER,        -- heure de la simulation (1 step = 1 heure, 744 = 30 jours)
  type             VARCHAR,        -- PAYMENT, TRANSFER, CASH_OUT, CASH_IN, DEBIT
  amount           NUMBER(18,2),   -- montant de la transaction
  name_orig        VARCHAR,        -- compte émetteur
  oldbalance_orig  NUMBER(18,2),   -- solde de l'émetteur avant
  newbalance_orig  NUMBER(18,2),   -- solde de l'émetteur après
  name_dest        VARCHAR,        -- compte destinataire
  oldbalance_dest  NUMBER(18,2),   -- solde du destinataire avant
  newbalance_dest  NUMBER(18,2),   -- solde du destinataire après
  is_fraud         INTEGER,        -- 1 = transaction frauduleuse
  is_flagged_fraud INTEGER         -- 1 = bloquée par la règle métier existante
);

-- -------------------------------------------------------------
-- PARTIE B : lien sécurisé avec S3 (storage integration)
-- Remplace l'ARN du rôle et le nom du bucket par les tiens
-- -------------------------------------------------------------
CREATE OR REPLACE STORAGE INTEGRATION S3_INT_PAYSIM
  TYPE = EXTERNAL_STAGE
  STORAGE_PROVIDER = 'S3'
  ENABLED = TRUE
  STORAGE_AWS_ROLE_ARN = 'arn:aws:iam::ID_DE_TON_COMPTE_AWS:role/snowflake-paysim-role'
  STORAGE_ALLOWED_LOCATIONS = ('s3://NOM_DE_TON_BUCKET/paysim/');

-- Récupère STORAGE_AWS_IAM_USER_ARN et STORAGE_AWS_EXTERNAL_ID
-- et colle-les dans aws/trust_policy.json (relation d'approbation du rôle IAM)
DESC INTEGRATION S3_INT_PAYSIM;

-- -------------------------------------------------------------
-- PARTIE C : stage externe et chargement (après mise à jour du rôle IAM)
-- -------------------------------------------------------------
CREATE OR REPLACE STAGE STG_S3_PAYSIM
  STORAGE_INTEGRATION = S3_INT_PAYSIM
  URL = 's3://NOM_DE_TON_BUCKET/paysim/'
  FILE_FORMAT = FF_CSV_PAYSIM;

-- Vérifie que Snowflake voit bien le fichier
LIST @STG_S3_PAYSIM;

COPY INTO TRANSACTIONS
  FROM @STG_S3_PAYSIM
  ON_ERROR = 'ABORT_STATEMENT';

-- Contrôle du chargement : 6 362 620 lignes attendues
SELECT COUNT(*) AS nb_lignes FROM TRANSACTIONS;
