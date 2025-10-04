from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
import pandas as pd
import numpy as np

app = FastAPI()

# Enable CORS for POST
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "OPTIONS"],
    allow_headers=["*"],
)

# Load telemetry from /data
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
data_file = DATA_DIR / "telemetry.csv"
if data_file.exists():
    df = pd.read_csv(data_file)
    df.columns = [c.lower() for c in df.columns]
else:
    df = pd.DataFrame(columns=["region", "latency_ms", "uptime"])

class CheckRequest(BaseModel):
    regions: list[str]
    threshold_ms: float

@app.post("/check")
def check_metrics(req: CheckRequest):
    if df.empty:
        raise HTTPException(status_code=500, detail="No telemetry data available")

    result = {}
    for region in req.regions:
        sub = df[df["region"].str.lower() == region.lower()]
        if sub.empty:
            result[region] = {"avg_latency": None, "p95_latency": None, "avg_uptime": None, "breaches": 0}
        else:
            avg_latency = float(sub["latency_ms"].mean())
            p95_latency = float(np.percentile(sub["latency_ms"], 95))
            avg_uptime = float(sub["uptime"].mean())
            breaches = int((sub["latency_ms"] > req.threshold_ms).sum())
            result[region] = {
                "avg_latency": avg_latency,
                "p95_latency": p95_latency,
                "avg_uptime": avg_uptime,
                "breaches": breaches
            }
    return result
