import os
import json
import logging
import pickle
import time
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

# Scopes required to read photos
SCOPES = ['https://www.googleapis.com/auth/photoslibrary.readonly']

TOKEN_FILE = 'token.json'
CREDENTIALS_FILE = 'client_secret.json'

def authenticate():
    creds = None
    # The file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first
    # time.
    if os.path.exists(TOKEN_FILE):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
        except Exception as e:
            logging.error(f"Error loading credentials: {e}")

    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                logging.error(f"Error refreshing token: {e}")
                creds = None

        if not creds:
            if not os.path.exists(CREDENTIALS_FILE):
                logging.error(f"Credentials file '{CREDENTIALS_FILE}' not found. Please download it from Google Cloud Console.")
                return None

            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES)

            # run_console() is deprecated/removed in newer versions.
            # Using run_local_server() is standard.
            # On a headless Pi, you can use SSH port forwarding: ssh -L 8080:localhost:8080 pi@ip
            logging.info("Starting authentication flow...")
            logging.info("If running headless, ensure you forward the port (e.g. 8080).")

            # Using a fixed port helps with port forwarding
            creds = flow.run_local_server(port=8080, open_browser=False)

        # Save the credentials for the next run
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())

    return creds

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    authenticate()
