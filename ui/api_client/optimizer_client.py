import os
import json

import requests

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


if load_dotenv:
    load_dotenv()
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


def _clean_topic(topic):
    return str(topic).strip().strip("[]").strip().strip("\"'")


def parse_target_topics(raw_topics):
    if isinstance(raw_topics, list):
        return [_clean_topic(topic) for topic in raw_topics if _clean_topic(topic)]

    raw_topics = raw_topics.strip()
    if not raw_topics:
        return []

    try:
        parsed = json.loads(raw_topics)
    except json.JSONDecodeError:
        parsed = None

    if isinstance(parsed, list):
        return [_clean_topic(topic) for topic in parsed if _clean_topic(topic)]

    return [
        _clean_topic(topic)
        for topic in raw_topics.split(",")
        if _clean_topic(topic)
    ]


def run_optimizer(target_topics, budget):
    payload = {
        "target_topics": parse_target_topics(target_topics),
        "max_budget": budget
    }

    response = requests.post(f"{API_BASE_URL}/optimizer/run", json=payload)

    return response.json()
