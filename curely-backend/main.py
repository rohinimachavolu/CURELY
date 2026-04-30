from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import httpx
import os
import json
from datetime import datetime

app = FastAPI(title="Curely API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama3-8b-8192"

# --- In-memory store (replace with DB in prod) ---
medical_records = []
lab_reports = []

# --- Models ---
class MedicalRecord(BaseModel):
    id: Optional[str] = None
    date: str
    condition: str
    doctor: str
    notes: str
    medications: List[str] = []

class LabReport(BaseModel):
    id: Optional[str] = None
    date: str
    test_name: str
    values: dict  # e.g. {"Hemoglobin": "13.5 g/dL", "WBC": "7000 /µL"}
    notes: Optional[str] = ""

class WellnessTipsRequest(BaseModel):
    medical_history: List[dict] = []
    lab_reports: List[dict] = []
    user_context: Optional[str] = ""

# --- Medical History ---
@app.get("/api/medical-records")
def get_medical_records():
    return medical_records

@app.post("/api/medical-records")
def add_medical_record(record: MedicalRecord):
    record.id = f"rec_{len(medical_records)+1}_{int(datetime.now().timestamp())}"
    medical_records.append(record.dict())
    return record

@app.delete("/api/medical-records/{record_id}")
def delete_medical_record(record_id: str):
    global medical_records
    medical_records = [r for r in medical_records if r["id"] != record_id]
    return {"status": "deleted"}

# --- Lab Reports ---
@app.get("/api/lab-reports")
def get_lab_reports():
    return lab_reports

@app.post("/api/lab-reports")
def add_lab_report(report: LabReport):
    report.id = f"lab_{len(lab_reports)+1}_{int(datetime.now().timestamp())}"
    lab_reports.append(report.dict())
    return report

@app.delete("/api/lab-reports/{report_id}")
def delete_lab_report(report_id: str):
    global lab_reports
    lab_reports = [r for r in lab_reports if r["id"] != report_id]
    return {"status": "deleted"}

# --- AI Wellness Tips via Groq ---
@app.post("/api/wellness-tips")
async def get_wellness_tips(req: WellnessTipsRequest):
    if not GROQ_API_KEY:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY not set")

    history_summary = json.dumps(req.medical_history, indent=2) if req.medical_history else "None"
    lab_summary = json.dumps(req.lab_reports, indent=2) if req.lab_reports else "None"

    prompt = f"""You are a compassionate, knowledgeable health assistant. Based on the user's medical history and lab reports below, provide 5 personalized, actionable wellness tips. Be specific, warm, and evidence-based. Format as a JSON array of objects with keys: "title", "tip", "category" (one of: nutrition, exercise, sleep, mental_health, prevention).

Medical History:
{history_summary}

Lab Reports:
{lab_summary}

Additional context: {req.user_context or "None"}

Respond ONLY with a valid JSON array. No preamble, no markdown."""

    async with httpx.AsyncClient() as client:
        response = await client.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 1000,
                "temperature": 0.7,
            },
            timeout=30,
        )

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Groq error: {response.text}")

    content = response.json()["choices"][0]["message"]["content"]
    try:
        tips = json.loads(content)
    except json.JSONDecodeError:
        import re
        match = re.search(r'\[.*\]', content, re.DOTALL)
        if match:
            tips = json.loads(match.group())
        else:
            raise HTTPException(status_code=500, detail="Failed to parse Groq response")

    return {"tips": tips}

# --- Health Chart Data ---
@app.get("/api/chart-data")
def get_chart_data():
    """Aggregate numeric lab values over time for charting."""
    chart_data = {}
    for report in lab_reports:
        date = report["date"]
        for key, val in report["values"].items():
            # extract numeric part
            import re
            num_match = re.search(r"[\d.]+", str(val))
            if num_match:
                numeric = float(num_match.group())
                if key not in chart_data:
                    chart_data[key] = []
                chart_data[key].append({"date": date, "value": numeric, "raw": val})

    # sort each series by date
    for key in chart_data:
        chart_data[key].sort(key=lambda x: x["date"])

    return chart_data

@app.get("/")
def root():
    return {"message": "Curely API is running"}
