import os
import traceback
from firebase_admin import credentials, initialize_app, get_app

# Adjust if your config path is different
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASTRO_PATH = os.path.join(PROJECT_ROOT, "app", "config", "firebase_astrologer.json")

def get_astrologer_app():
    """
    Idempotently return a firebase app for astrologer project.
    Initializes only once, avoids double-init and _apps hack.
    """
    try:
        return get_app("astrologer")
    except ValueError:
        # Not initialized → init now
        if not os.path.exists(ASTRO_PATH):
            raise RuntimeError(f"Firebase service account not found at: {ASTRO_PATH}")

        try:
            cred = credentials.Certificate(ASTRO_PATH)
            return initialize_app(cred, name="astrologer")
        except Exception:
            traceback.print_exc()
            raise
