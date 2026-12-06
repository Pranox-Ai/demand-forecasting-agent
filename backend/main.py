
import sys
import json
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# Locate project and source directories
ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"

sys.path.insert(0, str(SRC_DIR))

from agent import run_agent


# Initialize FastAPI
app = FastAPI(
    title="DemandAI API",
    description="Demand Forecasting and Inventory Optimization API",
    version="1.0"
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Inventory request model
class InventoryRequest(BaseModel):
    store: int = Field(ge=1)
    family: str = Field(min_length=1)
    on_hand: float = Field(ge=0)
    on_order: float = Field(default=0, ge=0)
    lead_time: int = Field(default=2, ge=1, le=60)
    review_days: int = Field(default=7, ge=1, le=30)
    service: float = Field(default=0.95)


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to DemandAI API",
        "status": "Running"
    }


# Health endpoint
@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "backend": "FastAPI",
        "project": "DemandAI"
    }


# Convert DataFrame into JSON
def dataframe_to_json(df):
    return json.loads(
        df.to_json(orient="records", date_format="iso")
    )


# Dashboard endpoint
@app.get("/api/dashboard")
def dashboard(store: int = 1):

    try:
        result = run_agent(store=store)

        return {
            "store": store,
            "forecast": dataframe_to_json(result["forecast"]),
            "base": dataframe_to_json(result["base"]),
            "recent": dataframe_to_json(result["recent"]),
            "recommendations": dataframe_to_json(
                result["recommendations"]
            ),
            "alerts": result["alerts"],
            "stock": dataframe_to_json(result["stock"]),
            "data_note": (
                "Historical Ecuador dataset. "
                "Inventory figures are illustrative."
            )
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# Inventory optimization endpoint
@app.post("/api/inventory/optimize")
def optimize_inventory(request: InventoryRequest):

    try:

        # Validate service level
        if request.service not in [0.90, 0.95, 0.99]:
            raise HTTPException(
                status_code=400,
                detail="Service level must be 0.90, 0.95 or 0.99."
            )

        # Create custom stock DataFrame
        stock = pd.DataFrame([{
            "family": request.family.strip().upper(),
            "on_hand": request.on_hand,
            "on_order": request.on_order
        }])

        # Run inventory optimization
        result = run_agent(
            store=request.store,
            stock=stock,
            lead_time=request.lead_time,
            review_days=request.review_days,
            service=request.service
        )

        recommendations = result["recommendations"]

        # Check recommendation availability
        if recommendations.empty:
            raise HTTPException(
                status_code=400,
                detail=(
                    "No recommendation available. "
                    "Check the store and product category."
                )
            )

        return {
            "store": request.store,
            "recommendations": dataframe_to_json(
                recommendations
            ),
            "alerts": result["alerts"],
            "message": "Inventory optimization completed."
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
