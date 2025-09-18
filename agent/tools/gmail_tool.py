#!/usr/bin/env python3
"""
Outil CLI pour envoyer des e-mails via l’API Gmail (OAuth2).

Prérequis
---------
1) Côté GCP :
   - Activer la Gmail API sur un projet.
   - Créer un client OAuth 2.0 **Desktop app** et télécharger `credentials.json`.
   - Dans l’écran de consentement, ajouter l’adresse Gmail utilisée comme **Test user**.
2) Côté Python :
   - `pip install google-api-python-client google-auth google-auth-oauthlib google-auth-httplib2`

Fonctionnement
--------------
- Au premier lancement, le script ouvre un serveur local d’auth Google (OAuth2) et
  génère un `token.json` réutilisé pour les exécutions suivantes (refresh token).
- Le scope est minimal : `https://www.googleapis.com/auth/gmail.send`.
- L’envoi s’effectue via `users.messages.send` (base64url du message MIME).

Usage (exemples)
----------------
- Texte simple :
    python gmail_tool.py --to "dest@example.com" --subject "Test" --body "Bonjour"

- HTML :
    python gmail_tool.py --to "dest@example.com" --subject "HTML" --body "<b>Hello</b>" --html

- CC / BCC / PJ :
    python gmail_tool.py --to "a@ex.com,b@ex.com" --cc "c@ex.com" --bcc "d@ex.com" \
        --subject "Avec PJ" --body "Voir PJ" --attach "./rapport.pdf,./note.txt"

Notes de sécurité
-----------------
- Ne **committe** jamais `credentials.json` ni `token.json`.
- Pour changer d’expéditeur (autre compte Gmail), **supprime `token.json`** puis relance.
"""

import os, sys, base64, argparse
from typing import List, Optional
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email import encoders

from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

# Get the project root directory (parent of the agent directory)
# Now we need to go up 3 levels: tools -> agent -> project_root
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CREDENTIALS_FILE = os.path.join(PROJECT_ROOT, "credentials", "credentials.json")   # téléchargé depuis GCP console
TOKEN_FILE = os.path.join(PROJECT_ROOT, "credentials", "token.json")               # sera généré après la première connexion


def _normalize(csv: Optional[str]) -> List[str]:
    """Transforme une liste CSV en liste Python propre (sans espaces vides)."""
    return [x.strip() for x in (csv or "").split(",") if x.strip()]


def _load_creds() -> Credentials:
    """
    Charge des identifiants OAuth2 valides pour l’API Gmail.

    Logique :
    - Si `token.json` existe et est valide → on le réutilise.
    - S’il est expiré mais possède un refresh token → on le rafraîchit.
    - Sinon → on lance un flow OAuth2 local (ouvre le navigateur) et on persiste `token.json`.

    Returns:
        Credentials: Identifiants OAuth2 prêts à l’emploi pour googleapiclient.
    """
    creds = None
    if os.path.exists(TOKEN_FILE):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
        except Exception:
            creds = None

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        return creds

    if not os.path.exists(CREDENTIALS_FILE):
        sys.exit("[ERR] credentials.json manquant")

    # Ici on utilise run_local_server car tu es en local (navigateur dispo)
    flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent")

    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())
    return creds


def _message(to: List[str],
             cc: List[str],
             bcc: List[str],
             subject: str,
             body: str,
             html: bool,
             attachments: List[str]) -> dict:
    """
    Construit le message MIME et le sérialise en base64url pour la Gmail API.

    Args:
        to: Liste des destinataires (To).
        cc: Liste des destinataires en copie (Cc).
        bcc: Liste des destinataires en copie cachée (Bcc).
        subject: Sujet de l’e-mail.
        body: Corps du message (texte ou HTML selon `html`).
        html: Si True, envoie le corps en `text/html`, sinon `text/plain`.
        attachments: Chemins de fichiers à joindre (facultatif).

    Returns:
        dict: Payload attendu par `users.messages.send` (clé `raw`).
    """
    subtype = "html" if html else "plain"
    attachments = attachments or []
    if attachments:
        msg = MIMEMultipart()
        msg.attach(MIMEText(body, subtype, "utf-8"))
    else:
        msg = MIMEText(body, subtype, "utf-8")

    if to:
        msg["To"] = ", ".join(to)
    if cc:
        msg["Cc"] = ", ".join(cc)
    if bcc:
        msg["Bcc"] = ", ".join(bcc)
    msg["Subject"] = subject

    for path in attachments:
        part = MIMEBase("application", "octet-stream")
        with open(path, "rb") as f:
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f'attachment; filename="{os.path.basename(path)}"')
        if isinstance(msg, MIMEMultipart):
            msg.attach(part)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    return {"raw": raw}


def send_email(to: List[str],
               subject: str,
               body: str,
               html: bool = False,
               cc: Optional[List[str]] = None,
               bcc: Optional[List[str]] = None,
               attachments: Optional[List[str]] = None) -> str:
    """
    Envoie un e-mail via l’API Gmail au nom de l’utilisateur authentifié.

    Args:
        to: Liste des destinataires.
        subject: Sujet du message.
        body: Corps du message.
        html: Si True, interprète `body` comme HTML.
        cc: Liste des adresses en copie.
        bcc: Liste des adresses en copie cachée.
        attachments: Liste de chemins de pièces jointes.

    Returns:
        str: L’ID du message envoyé (Gmail message id).
    """
    service = build("gmail", "v1", credentials=_load_creds())
    body_raw = _message(to, cc or [], bcc or [], subject, body, html, attachments or [])
    res = service.users().messages().send(userId="me", body=body_raw).execute()
    return res.get("id")
