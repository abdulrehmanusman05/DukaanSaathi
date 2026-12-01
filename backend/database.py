import os
import logging
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("dukaansaathi")
logging.basicConfig(level=logging.INFO)

_db_client = None
_initialization_attempted = False

def get_db():
    """
    Initializes and returns the Google Cloud Firestore Client.
    Supports GCP Application Default Credentials (ADC) or explicit service account.
    """
    global _db_client, _initialization_attempted
    if _db_client is not None:
        return _db_client
    if _initialization_attempted:
        return None

    project_id = os.getenv("GCP_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")
    database_id = os.getenv("FIRESTORE_DATABASE", "(default)")
    creds_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    # If neither project_id, credentials path, nor GCP metadata flag is provided, avoid blocking metadata calls locally
    if not project_id and not creds_path and not os.getenv("K_SERVICE"):
        logger.info("No GCP_PROJECT_ID or GOOGLE_APPLICATION_CREDENTIALS configured. Running in offline/disconnected mode.")
        _initialization_attempted = True
        return None

    try:
        from google.cloud import firestore

        _initialization_attempted = True
        if project_id:
            logger.info(f"Connecting to Firestore for project: {project_id}, database: {database_id}")
            _db_client = firestore.Client(project=project_id, database=database_id)
        else:
            logger.info("Connecting to Firestore using default credentials...")
            _db_client = firestore.Client(database=database_id)
        
        logger.info("Firestore client initialized successfully.")
        return _db_client
    except Exception as e:
        logger.warning(f"Firestore initialization notice: {e}")
        return None

