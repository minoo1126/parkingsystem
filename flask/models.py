from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class ParkingLot(Base):
    __tablename__ = "parking_lots"

    id = Column(Integer, primary_key=True, index=True)
    name_zh = Column(String, nullable=False)
    address = Column(String, nullable=False)
    total_spaces = Column(Integer, nullable=False)

    realtime_status = relationship("RealtimeStatus", back_populates="parking_lot")
    predictions = relationship("Prediction", back_populates="parking_lot")


class RealtimeStatus(Base):
    __tablename__ = "realtime_status"

    id = Column(Integer, primary_key=True)
    parking_lot_id = Column(Integer, ForeignKey("parking_lots.id"))
    available_spaces = Column(Integer)
    timestamp = Column(DateTime, default=datetime.utcnow)

    parking_lot = relationship("ParkingLot", back_populates="realtime_status")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True)
    parking_lot_id = Column(Integer, ForeignKey("parking_lots.id"))
    prediction_time = Column(DateTime)
    predicted_available = Column(Integer)
    confidence_score = Column(Float)

    parking_lot = relationship("ParkingLot", back_populates="predictions")
