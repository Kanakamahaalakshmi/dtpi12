# Personalized Diet Recommender (Offline Streamlit Prototype)

Generates a daily meal plan based on user profile (age/sex/height/weight/activity), goal (lose/maintain/gain), diet preference, allergies, and cuisine. 
Uses Mifflin–St Jeor for energy target and heuristic macro fitting. No internet or external APIs required.

## Quick Start
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Files
- `app.py` — Main Streamlit UI
- `nutrition.py` — Calorie/macros, planner, and utilities
- `foods.csv` — Sample food database with nutrition per 100g + tags
- `config.yaml` — Macro templates & activity factors
- `requirements.txt` — Dependencies
- `tests/smoke_test.py` — Basic sanity check
