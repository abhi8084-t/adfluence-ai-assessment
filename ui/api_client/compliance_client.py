import os

import requests
from dotenv import load_dotenv


load_dotenv()
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


def scan_transcript(transcript, rules):
    payload = {
        "transcript": transcript,
        "brand_rules": rules
    }

    response = requests.post(f"{API_BASE_URL}/compliance/scan", json=payload)

    return response.json()
