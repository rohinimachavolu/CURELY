# Curely Backend

FastAPI backend for Curely — Personal Health Tracker.

## Setup

```bash
cd curely-backend
pip install -r requirements.txt
```

## Run

```bash
export GROQ_API_KEY=your_groq_api_key_here
uvicorn main:app --reload --port 8000
```

API will be live at http://localhost:8000

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/medical-records | Fetch all medical records |
| POST | /api/medical-records | Add a medical record |
| DELETE | /api/medical-records/{id} | Delete a record |
| GET | /api/lab-reports | Fetch all lab reports |
| POST | /api/lab-reports | Add a lab report |
| DELETE | /api/lab-reports/{id} | Delete a lab report |
| POST | /api/wellness-tips | Get AI wellness tips (Groq) |
| GET | /api/chart-data | Aggregated lab values for charts |
