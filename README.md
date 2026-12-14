# NexaOps AI — Day 1 Starter

This is a runnable Day 1 foundation with synthetic/offline sample data. External API fetching requires an internet connection and is optional.

## 1. Open the project
Extract the ZIP and open the `NexaOps_AI_Day1` folder in VS Code.

## 2. Create and activate a virtual environment (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell blocks activation, run this once in the current terminal:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. Install dependencies
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Run the data pipeline
Run these commands from the project root:
```powershell
python backend/ingestion/data_loader.py
python backend/preprocessing/data_cleaner.py
python backend/preprocessing/data_validator.py
python backend/preprocessing/data_merger.py
python backend/preprocessing/eda.py
```
Outputs are written to `backend/data/processed`, `backend/data/reports`, and `artifacts/charts`.

## 5. Optional external API example
Requires internet:
```powershell
python backend/ingestion/api_loader.py
```

## 6. Start the API
```powershell
uvicorn backend.api.main:app --reload
```
Open `http://127.0.0.1:8000/health` or `http://127.0.0.1:8000/docs`.

## 7. Run tests
```powershell
pytest -q
```

## Important
- Data is synthetic sample data for assessment practice, not real customer or employee information.
- This ZIP is a clean, self-contained Day 1 starter. It does not automatically include unverified edits from your local VS Code folder.
- Day 2–5 machine learning, RAG, LLM, agent, approval, and production integrations are not included yet.
