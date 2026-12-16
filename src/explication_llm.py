"""
Explication des alertes de fraude en langage clair avec un LLM.

Pour chaque transaction signalée, le LLM rédige 3 phrases pour un conseiller
non spécialiste de la data : niveau de risque, raisons, action recommandée.
API compatible OpenAI (Groq par défaut). Sans clé API, ou en cas d'erreur,
un mode secours produit une explication par règles simples.
"""
import os

import pandas as pd
from dotenv import load_dotenv

from src.config import LLM_BASE_URL_DEFAUT, LLM_MODELE_DEFAUT

load_dotenv()

CONSIGNES = (
    "Tu es un assistant pour les équipes anti-fraude d'une banque de détail. "
    "On te donne une transaction de paiement signalée comme suspecte par un modèle "
    "de machine learning, avec son score et les principaux facteurs qui ont fait "
    "réagir le modèle. Rédige en français, en 3 phrases maximum, pour un conseiller "
    "qui n'est pas spécialiste de la data : 1) le niveau de risque, 2) pourquoi la "
    "transaction est suspecte, en t'appuyant uniquement sur les éléments fournis, "
    "3) une action recommandée (vérifier, contacter le client, bloquer). "
    "N'invente aucune information absente des données. Les montants n'ont pas "
    "de devise : n'ajoute jamais de symbole monétaire (€, $)."
)


def montant(x: float) -> str:
    """PaySim ne précise pas de devise : montants en unités monétaires."""
    return f"{x:,.0f}".replace(",", " ")


def decrire(alerte: pd.Series) -> str:
    """Résumé structuré de la transaction, envoyé au LLM."""
    return (
        f"- Type d'opération : {alerte['TYPE']}\n"
        f"- Montant : {montant(alerte['AMOUNT'])}\n"
        f"- Solde de l'émetteur : {montant(alerte['OLDBALANCE_ORIG'])} avant, "
        f"{montant(alerte['NEWBALANCE_ORIG'])} après\n"
        f"- Solde du destinataire : {montant(alerte['OLDBALANCE_DEST'])} avant, "
        f"{montant(alerte['NEWBALANCE_DEST'])} après\n"
        f"- Heure : {int(alerte['HEURE'])} h\n"
        f"- Transactions déjà reçues par le destinataire : {int(alerte['NB_TX_DEST_AVANT'])}\n"
        f"- Score de fraude du modèle : {alerte['SCORE_FRAUDE']:.2f} (sur 1)\n"
        f"- Principaux facteurs : {alerte['PRINCIPAUX_FACTEURS']}"
    )


def expliquer_par_regles(alerte: pd.Series) -> str:
    """Mode secours, sans LLM."""
    niveau = "très élevé" if alerte["SCORE_FRAUDE"] >= 0.9 else "élevé"
    action = ("bloquer l'opération et contacter le client"
              if alerte["SCORE_FRAUDE"] >= 0.9 else "vérifier l'opération avec le client")
    return (f"Risque {niveau} (score {alerte['SCORE_FRAUDE']:.2f}). "
            f"Facteurs relevés par le modèle : {alerte['PRINCIPAUX_FACTEURS']}. "
            f"Action recommandée : {action}.")


def creer_client():
    """Client LLM si une clé est configurée, sinon None (mode secours)."""
    cle = os.getenv("LLM_API_KEY", "").strip()
    if not cle:
        return None, None
    from openai import OpenAI
    client = OpenAI(api_key=cle, base_url=os.getenv("LLM_BASE_URL", LLM_BASE_URL_DEFAUT))
    return client, os.getenv("LLM_MODEL", LLM_MODELE_DEFAUT)


def expliquer_par_llm(client, nom_modele: str, alerte: pd.Series) -> str:
    reponse = client.chat.completions.create(
        model=nom_modele,
        temperature=0.2,          # réponses stables et factuelles
        max_tokens=1000,          # marge pour la réflexion interne du modèle
        reasoning_effort="low",   # réflexion courte : la tâche est simple
        messages=[
            {"role": "system", "content": CONSIGNES},
            {"role": "user", "content": decrire(alerte)},
        ],
    )
    texte = (reponse.choices[0].message.content or "").strip()
    if not texte:
        raise ValueError("réponse vide du LLM")
    return texte


def expliquer_alertes(alertes: pd.DataFrame) -> str:
    """Renvoie un document Markdown avec une explication par alerte."""
    client, nom_modele = creer_client()
    print(f"  Explications par {'LLM (' + nom_modele + ')' if client else 'règles (mode secours)'}")

    blocs = ["# Alertes de fraude expliquées\n",
             f"{len(alertes)} transactions du jeu de test signalées par le modèle sans artefacts : "
             "alertes certaines, alertes intermédiaires et fausses alertes.\n"]
    for numero, (_, alerte) in enumerate(alertes.iterrows(), start=1):
        try:
            texte = (expliquer_par_llm(client, nom_modele, alerte) if client
                     else expliquer_par_regles(alerte))
        except Exception as erreur:  # quota dépassé, réseau... : on continue
            print(f"  Alerte {numero} : erreur LLM ({erreur.__class__.__name__}), mode secours")
            texte = expliquer_par_regles(alerte)

        verite = "fraude avérée" if alerte["IS_FRAUD"] == 1 else "transaction légitime"
        blocs.append(
            f"## Alerte {numero} – {alerte['TYPE']} de {montant(alerte['AMOUNT'])} "
            f"(score {alerte['SCORE_FRAUDE']:.2f})\n\n"
            f"{texte}\n\n"
            f"*Vérification a posteriori : {verite}.*\n"
        )
    return "\n".join(blocs)

