# Adfluence Intelligence Platform

FastAPI + Streamlit application for influencer campaign compliance and creator team optimization.

The project has two main modules:

- Brand Rule Checker: checks influencer transcript content against brand rules.
- Influencer Team Selector: selects the best non-conflicting creator team within a campaign budget.

## Features

- Streamlit UI for manual testing and demos.
- FastAPI backend with separate routes for compliance and optimization.
- Keyword-based brand rule scanning.
- LLM-based semantic compliance analysis through Groq/LangChain.
- Creator team optimization with budget checks, conflict checks, group discount, and topic-based scoring.
- Unit tests for validation, keyword scanning, budget rules, conflicts, topics, and default creator data.

## Project Structure

```text
app/
  challenge_1/              Brand rule checker backend
  challenge_2/              Influencer team selector backend
  common/                   Shared logging and LLM helpers
  main.py                   FastAPI entry point

ui/
  app.py                    Streamlit home page
  pages/                    Streamlit module pages
  components/               UI result components
  api_client/               UI-to-backend clients

tests/
  challenge_1/              Compliance tests
  challenge_2/              Optimizer tests

docs/                       Architecture and approach notes
```

## Setup

Run these commands from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a `.env` file if you want to use the LLM compliance flow with your own Groq key:

```text
GROQ_API_KEY=your_groq_api_key
LLM_MODEL=llama-3.3-70b-versatile
LLM_FALLBACK_MODEL=llama-3.1-8b-instant
API_BASE_URL=http://localhost:8000
```

## Run Backend

```powershell
uvicorn app.main:app --reload
```

Useful backend URLs:

- API root: `http://localhost:8000/`
- Swagger docs: `http://localhost:8000/docs`

## Run UI

Open a second terminal, activate the same virtual environment, then run:

```powershell
streamlit run ui/app.py
```

Default Streamlit URL:

```text
http://localhost:8501
```

## UI Pages

### Page 1: Brand Rule Checker

Inputs:

- Transcript
- Brand Rules, comma separated

Possible outputs:

- `Content Approved`
- `Content Rejected`

Example rejected test:

```text
Transcript:
This product gives guaranteed results in just seven days. It is the number one solution for fitness and wellness creators.

Brand Rules:
guaranteed results, number one
```

Expected:

```text
Content Rejected
```

Example approved test:

```text
Transcript:
I used this product during my morning routine. It helped me stay organized and made my wellness schedule easier to follow.

Brand Rules:
guaranteed results, number one
```

Expected:

```text
Content Approved
```

### Page 2: Influencer Team Selector

Inputs:

- Target Topics, comma separated
- Maximum Budget

Outputs:

- Selected Creators
- Campaign Cost
- Campaign Score

Example hard test:

```text
Target Topics:
tech, hardware, gadgets, fitness, wellness, running, nutrition, yoga, lifestyle, fashion, beauty, makeup, finance, investing, crypto, python, coding, sports, health, productivity

Maximum Budget:
50000
```

Expected:

```text
Selected Creators:
CR-01
CR-02
CR-03
CR-05

Campaign Cost:
17,100.00

Campaign Score:
769,250.00
```

## Optimizer Logic

The default creator dataset is stored here:

```text
app/challenge_2/data/default_creators.json
```

The optimizer:

1. Loads the default creators when the request does not provide a custom creator list.
2. Builds a bidirectional conflict graph.
3. Rejects any team containing conflicting creators.
4. Calculates campaign cost.
5. Applies a 10% group discount when more than 2 creators are selected.
6. Rejects teams above the maximum budget.
7. Calculates campaign score using Jaccard topic overlap and creator reach.
8. Returns the valid team with the highest campaign score.

Important default conflicts:

```text
CR-01 conflicts with CR-04
CR-03 conflicts with CR-06
```

So even with a high budget, all 6 creators cannot be selected together.

## API Endpoints

### Brand Rule Checker

```http
POST /compliance/scan
```

Example body:

```json
{
  "transcript": "This product gives guaranteed results.",
  "brand_rules": ["guaranteed results"]
}
```

### Influencer Team Selector

```http
POST /optimizer/run
```

Example body:

```json
{
  "target_topics": ["tech", "hardware", "fitness", "wellness", "lifestyle"],
  "max_budget": 14000
}
```

## Tests

Run all tests:

```powershell
python -m pytest
```

Run only challenge 1 tests:

```powershell
python -m pytest tests/challenge_1
```

Run only challenge 2 tests:

```powershell
python -m pytest tests/challenge_2
```

## Notes

- The UI expects the backend to run on `http://localhost:8000`.
- The backend allows Streamlit CORS from `http://localhost:8501`.
- The campaign budget is a maximum limit, not a target spend.
- Low campaign cost with a high budget is expected when the best valid creator team costs less than the maximum budget.
