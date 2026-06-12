# Architecture

Influencer AI has a FastAPI backend and a Streamlit frontend.

## Backend

- `app/main.py` creates the FastAPI app and registers routers.
- `challenge_1` handles transcript compliance scans.
- `challenge_2` handles creator cohort optimization.
- `common` contains shared logging and the base LLM abstraction.

## Frontend

- `ui/app.py` is the Streamlit entry page.
- `ui/pages` contains the two app workflows.
- `ui/components` contains reusable result and creator displays.
- `ui/api_client` calls the FastAPI backend.
