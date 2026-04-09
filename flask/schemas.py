from pydantic import BaseModel
from datetime import datetime

class ParkingLotCreate(BaseModel):
    name_zh: str
    address: str
    total_spaces: int

class ParkingLotResponse(ParkingLotCreate):
    id: int

    class Config:
        from_attributes = True

class RealtimeStatusResponse(BaseModel):
    parking_lot_id: int
    available_spaves: int
    timestamp: datetime

class PredictionResponse(BaseModel):
    parking_lot_id: int
    prediction_time: datetime
    predicted_available: int
    confidence_score: float | None
    