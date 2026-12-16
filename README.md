# Détection de fraude sur les paiements – AWS S3, Snowflake, Python et LLM

Projet de data science sur environ 6,3 millions de transactions de paiement (jeu de données PaySim) :
ingestion depuis Amazon S3 vers Snowflake, indicateurs de pilotage en SQL, préparation des variables
avec Snowpark, segmentation des comptes, modèle de détection de fraude et explication des alertes
en langage clair grâce à un LLM.

> README en cours de rédaction : il sera complété avec les résultats à la fin du projet.

## Architecture

```
Fichier PaySim (CSV) → Amazon S3 → Snowflake (storage integration + stage externe)
  → RAW.TRANSACTIONS → indicateurs SQL → variables (Snowpark) → modèle de fraude → explication LLM
```

L'accès de Snowflake à S3 passe par une **storage integration** et un **rôle IAM** en lecture seule
limité au dossier `paysim/` : aucune clé d'accès AWS n'est stockée dans Snowflake ni dans le code.

## Lancer le projet

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # puis remplir les identifiants
```

1. Déposer le fichier PaySim dans `s3://<bucket>/paysim/`.
2. Créer la politique `aws/s3_read_policy.json` et le rôle IAM associé.
3. Exécuter `sql/01_setup.sql` dans Snowsight (parties A, B puis C), en mettant à jour
   la relation d'approbation du rôle avec `aws/trust_policy.json` entre les parties B et C.
4. Exécuter `sql/02_indicateurs.sql`.

## Données

[PaySim – Synthetic Financial Datasets For Fraud Detection](https://www.kaggle.com/datasets/ealaxi/paysim1) (Kaggle).
