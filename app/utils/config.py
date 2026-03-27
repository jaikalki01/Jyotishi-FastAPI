import os
from dotenv import load_dotenv

# Load variables from .env
load_dotenv()

app_id = os.getenv("AGORA_APP_ID")
app_certificate = os.getenv("AGORA_APP_CERTIFICATE")

if not app_id or not app_certificate:
    raise ValueError("Agora App ID or Certificate is missing in .env file")
