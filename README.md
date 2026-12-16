# Détection de fraude aux paiements : AWS S3, Snowflake, XGBoost et LLM

Pipeline de bout en bout pour détecter les transactions frauduleuses sur **6,36 millions de paiements** :
ingestion depuis AWS S3, analyse SQL et préparation des variables dans Snowflake (Snowpark),
modèle XGBoost, puis **explication des alertes en langage clair par un LLM** pour les équipes anti-fraude.

## Architecture

```mermaid
flowchart LR
    A[CSV PaySim<br/>6,36 M transactions] --> B[AWS S3]
    B -->|stage externe + COPY INTO| C[(Snowflake<br/>RAW.TRANSACTIONS)]
    C -->|SQL| D[Indicateurs<br/>de fraude]
    C -->|Snowpark| E[(ANALYTICS.<br/>FEATURES_TRANSACTIONS)]
    E --> F[XGBoost<br/>+ valeurs SHAP]
    F --> G[Alertes]
    G --> H[LLM<br/>explications en français]
```

| Étape | Outils |
|---|---|
| Stockage des données brutes | AWS S3, IAM (utilisateur dédié en lecture seule) |
| Entrepôt de données | Snowflake : stage externe, `COPY INTO`, schémas RAW / ANALYTICS |
| Analyse exploratoire | SQL (agrégations, fonctions de fenêtre, `RANK`) |
| Préparation des variables | Snowpark Python, exécuté dans Snowflake |
| Modélisation | XGBoost, scikit-learn, SHAP (`pred_contribs`) |
| Explication des alertes | LLM via API compatible OpenAI (Groq, `openai/gpt-oss-120b`) |

## Données

[PaySim](https://www.kaggle.com/datasets/ealaxi/paysim1) : jeu de données synthétique de paiements mobiles, simulé à partir de données réelles.
6 362 620 transactions sur 30 jours, dont **8 213 fraudes (0,13 %)**. Les montants n'ont pas de devise.

Les auteurs du jeu de données précisent que les transactions détectées comme frauduleuses sont annulées. Ils déconseillent donc d'utiliser les colonnes de solde de l'émetteur pour détecter la fraude. C'est l'une des raisons du **modèle sans artefacts** présenté plus bas.

## Ce que montrent les données (requêtes SQL)

Les requêtes sont dans [`sql/02_indicateurs.sql`](sql/02_indicateurs.sql).

- La fraude ne touche que **deux types d'opération** : les virements (`TRANSFER`, 0,77 % de fraude) et les retraits (`CASH_OUT`, 0,18 %).
- **La nuit est à risque** : entre 3 h et 6 h, 16 à 22 % des transactions sont frauduleuses.
- **La règle métier existante ne fonctionne pas** : elle ne détecte que 16 fraudes sur 8 213 (rappel de 0,2 %).
- Le schéma type est un **compte vidé en une seule opération**. Dans PaySim, ce schéma est presque toujours frauduleux, ce qui pose un problème de réalisme (voir plus bas).

## Préparation des variables (Snowpark)

Les calculs sont faits **dans Snowflake**, sans rapatrier les 6 millions de lignes ([`src/features.py`](src/features.py)).
On ne garde que les virements et les retraits : 2,77 millions de lignes, dont 0,30 % de fraudes.

- **Temps** : heure, transaction de nuit.
- **Cohérence des soldes** : écart entre le solde attendu et le solde observé, côté émetteur et côté destinataire.
- **Comportement** : montant rapporté au solde, compte vidé, soldes nuls.
- **Historique du destinataire** : nombre et montant moyen des transactions *déjà reçues*. Ces variables sont calculées avec une fonction de fenêtre limitée au passé (`rows_between(UNBOUNDED_PRECEDING, -1)`), pour éviter toute fuite d'information du futur.

## Modèle et résultats

- **Échantillon** : toutes les fraudes, plus 25 % des transactions normales (tirage reproductible par hachage). Les métriques sont **repondérées** pour refléter la vraie proportion de fraudes.
- **Modèle** : XGBoost avec `scale_pos_weight` pour compenser le déséquilibre des classes.
- **Découpage** : 70 % apprentissage (488 906 lignes) et 30 % test (209 532 lignes), stratifié.
- **Métrique principale** : la **PR-AUC**. Avec 0,3 % de fraudes, l'exactitude et même la ROC-AUC sont trompeuses.

Deux modèles sont comparés.

| Métrique (jeu de test) | Modèle complet | Modèle sans artefacts |
|---|---|---|
| PR-AUC | 0,996 | **0,911** |
| ROC-AUC | 0,999 | 0,997 |
| Précision / rappel au seuil 0,5 | 0,995 / 0,996 | 0,237 / 0,961 |
| Précision / rappel au seuil optimal (F1) | 1,000 / 0,996 | 0,960 / 0,821 |

**Pourquoi deux modèles ?** Le modèle complet est presque parfait, et c'est suspect. Il s'appuie sur des variables
qui reproduisent la façon dont PaySim *génère* ses fraudes (compte vidé, incohérence du solde émetteur…).
Ces variables sont des **artefacts de simulation**, peu probables dans des données bancaires réelles.
Le **modèle sans artefacts** les retire : ses performances sont plus réalistes, et c'est lui qui est utilisé pour les alertes.

<p>
  <img src="reports/courbe_precision_rappel.png" width="48%" alt="Courbe précision-rappel">
  <img src="reports/importance_sans_artefacts.png" width="48%" alt="Variables les plus utiles, modèle sans artefacts">
</p>

## Explication des alertes par un LLM

Un score de 0,94 ne dit rien à un conseiller. Pour chaque alerte, le pipeline :

1. calcule les **3 facteurs** qui ont le plus poussé le score vers la fraude (valeurs SHAP) ;
2. envoie au LLM un **résumé structuré** de la transaction : montants, soldes, heure, historique, score et facteurs. Les identifiants de comptes ne sont pas envoyés ;
3. demande **3 phrases** : le niveau de risque, les raisons (uniquement à partir des données fournies) et l'action recommandée.

Le LLM **explique, il ne décide pas** : la décision reste au modèle et au conseiller.
Le code fonctionne avec toute API compatible OpenAI, et le modèle se change dans `.env`.
Sans clé API, ou en cas d'erreur, un **mode secours** produit une explication par règles, et le pipeline ne s'arrête pas.

Le rapport [`reports/alertes_expliquees.md`](reports/alertes_expliquees.md) présente 10 alertes variées : fraudes au score maximal, fraudes au score intermédiaire et fausses alertes. Deux exemples :

> **Alerte 5, CASH_OUT de 303 847 (score 0,94)**, fraude avérée.
> *Le risque de fraude est très élevé (score 0,94). La transaction est suspecte car elle vide complètement le solde de l'émetteur, se fait à 22 h et porte un montant très important. Il est recommandé de bloquer immédiatement l'opération et de contacter le client pour vérification.*

> **Alerte 9, CASH_OUT de 45 459 (score 1,00)**, transaction légitime.
> *Le risque de fraude est maximal (score = 1,00). La transaction est suspecte parce qu'elle a eu lieu à 2 h du matin, que le solde de l'émetteur était très faible avant le paiement (45 665) et que le montant transféré (45 459) est très proche de ce solde […]*

L'alerte 9 est une **fausse alerte** : la transaction est légitime mais ressemble trait pour trait à une fraude.
C'est pour ce type de cas que la validation humaine reste indispensable.

## Structure du projet

```
fraude-paiements-snowflake/
├── aws/
│   └── s3_read_policy.json     # politique IAM en lecture seule sur le bucket
├── sql/
│   ├── 01_setup.sql            # base, warehouse, stage S3, chargement COPY INTO
│   └── 02_indicateurs.sql      # analyse exploratoire de la fraude
├── src/
│   ├── config.py               # paramètres centralisés
│   ├── connexion.py            # session Snowpark
│   ├── features.py             # variables calculées dans Snowflake
│   ├── donnees.py              # échantillonnage, poids, découpage
│   ├── modele.py               # entraînement et évaluation XGBoost
│   ├── visualisation.py        # graphiques
│   ├── alertes.py              # sélection des alertes et facteurs SHAP
│   ├── explication_llm.py      # explications par LLM, avec mode secours
│   └── main.py                 # point d'entrée du pipeline
├── reports/                    # métriques, graphiques, alertes expliquées
└── requirements.txt
```

## Lancer le projet

1. Exécuter [`sql/01_setup.sql`](sql/01_setup.sql) dans Snowflake, après avoir remplacé les identifiants AWS du stage.
2. Installer l'environnement Python :
   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   pip install -r requirements.txt
   ```
3. Créer un fichier `.env` à la racine. Il n'est jamais versionné.
   ```
   SNOWFLAKE_ACCOUNT=...
   SNOWFLAKE_USER=...
   SNOWFLAKE_PASSWORD=...
   LLM_API_KEY=...                 # facultatif : sans clé, mode secours
   LLM_MODEL=openai/gpt-oss-120b   # facultatif
   ```
4. Lancer le pipeline :
   ```bash
   python -m src.main                   # toutes les étapes
   python -m src.main --etape features  # variables Snowpark
   python -m src.main --etape modele    # modèle, graphiques, alertes
   python -m src.main --etape llm       # explication des alertes
   ```

## Pistes d'amélioration

- Tester le pipeline sur des données bancaires réelles, où les artefacts de PaySim n'existent pas.
- Ajouter des variables sur l'historique de l'émetteur. Dans PaySim, chaque émetteur n'apparaît qu'une fois, ce qui rend ces variables impossibles à calculer.
- Choisir le seuil d'alerte à partir des coûts métier : coût d'une fraude manquée contre coût d'une vérification inutile.
- Automatiser le rafraîchissement avec des tâches Snowflake (`TASK`) et déployer le modèle en fonction Snowpark (UDF).

---

## Sources

- **Jeu de données** : E. A. Lopez-Rojas, *Synthetic Financial Datasets For Fraud Detection* (PaySim), Kaggle, sous licence CC BY-SA 4.0 : https://www.kaggle.com/datasets/ealaxi/paysim1
- **Article de référence** : E. A. Lopez-Rojas, A. Elmir et S. Axelsson, « PaySim: A financial mobile money simulator for fraud detection », *28th European Modeling and Simulation Symposium (EMSS)*, 2016 : https://msc-les.org/proceedings/emss/emss2016/emss2016_249.html

---

Projet réalisé par **Amadou Diallo**, Data Analyst / Data Scientist.
