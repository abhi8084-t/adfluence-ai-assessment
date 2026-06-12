"""
challenge_2/services/creator_repository.py

Loads the default creator pool from backend data.
"""
import json
from functools import lru_cache
from pathlib import Path

from app.challenge_2.models.optimizer_models import Creator

DEFAULT_CREATORS_PATH = Path(__file__).resolve().parents[1] / "data" / "default_creators.json"


@lru_cache(maxsize=1)
def load_default_creators() -> list[Creator]:
    with DEFAULT_CREATORS_PATH.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return [Creator(**creator) for creator in data]
