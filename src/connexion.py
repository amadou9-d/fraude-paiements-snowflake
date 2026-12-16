"""Connexion à Snowflake via Snowpark, à partir des identifiants du fichier .env."""
import os

from dotenv import load_dotenv

from src.config import BASE, ROLE, WAREHOUSE

load_dotenv()


def get_session():
    """Ouvre et renvoie une session Snowpark."""
    from snowflake.snowpark import Session

    return Session.builder.configs({
        "account": os.environ["SNOWFLAKE_ACCOUNT"],
        "user": os.environ["SNOWFLAKE_USER"],
        "password": os.environ["SNOWFLAKE_PASSWORD"],
        "role": ROLE,
        "warehouse": WAREHOUSE,
        "database": BASE,
        "schema": "ANALYTICS",
    }).create()
