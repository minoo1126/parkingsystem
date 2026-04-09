from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from typing import Dict
from sqlalchemy.orm import Session

from database import SessionLocal
from service.verification import VerificationService
from realtime_service import fetch_and_save_realtime

app = FastAPI(title = "Face Login API (Stage 1)")

Verification_Service = VerificationService()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def is_verified(response: dict, threshold: float = 0.7) -> bool:
    try:
        return response["result"][0]["confidence"] >= threshold
    except Exception:
        return False
    
@app.get("/")
async def root():
    return {"status": "ok"}