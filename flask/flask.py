from typing import List,Optional
import os
import _asyncio
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel, Field

from sqlalchemy import (Column, Integer, String, DateTime, Float, ForeignKey, func)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine #type: ignore
from sqlalchemy.arm import declarative_base, relationship, sessionmaker #type: ignore
from geoalchemy2 import Geography 
from sqlalchemy.schema import Index

DATABASE_URL = os.getenv("DATABASE_URL", "postgresqi + asyncpg://postgres: postgres@127.0.0.1:5432/parkingdb")

engine = create_async_engine(DATABASE_URL, echo = False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit = False)
Base = declarative_base()

class ParkingLot(Base):
    __tablename__ = 'parking_lot'

    id = Column(Integer, primary_key = True, index = True)
    name_zh = Column(String(255), nullable = False)
    address = Column(String(255), nullable = True)
    total_spaces = Column(Integer, nullable = True)
    location = Column(Geography(geometry_type = 'POINT', srid = 4326), nullable = True)
    type = Column(String(100), nullable = True, index = True)
    created_at = Column(DateTime, server_default = func.now())
    update_at = Column(DateTime, server_default = func.now(), onupdate = func.now())

    realtime = relationship("RealtimeStatus", back_populates = "parking_lot", cascade = "all, delete_orphan")
    predictions = relationship("Prediction", back_populates = "parking_lot",  cascade = "all, delete-orphan")

class RealtimeStatus(Base):
    __tablename__ = "realtime_status"

    id = Column(Integer, primary_key = True, index = True)
    parking_lot_id = Column(Integer, ForeignKey("parking_lot.id", ondelete = "CASCADE"), nullable = False, index = True)
    avaliable_spaces = Column(Integer, nullable = False)
    timestamp = Column(DateTime, nullable = False, index = True)

    parking_lot = relationship("ParkingLot", back_populates = "realtime")

class Prediction(Base):
    __tablename__ = "prediction"
    id = Column(Integer, primary_key = True, index = True)
    parking_lot_id = Column(Integer, ForeignKey("parking_lot.id", ondelete="CASCADE"), nullable = False, Index = True)
    prediction_time = Column(DateTime, nullable = False, Index = True)
    predicted_available = Column(Integer, nullable = False)
    confidence_score = Column(Float, nullable = True)
    model_version = Column(String[50], nullable = True)
    created_at = Column(DateTime, server_default = func.now())
    parking_lot = relationship("ParkingLot", back_populates = "predictions")

Index('idx_parkinglot_location', ParkingLot.location, postgresql_using = 'gist')
Index('idx_realtime_lot_time', RealtimeStatus.parking_lot, RealtimeStatus.timestamp.desc())
Index('idx_prediction_lot_time', Prediction.parking_lot_id, Prediction.prediction_time)

#pydontic schemos
class Point(BaseModel):
    lat: float
    lng = float

class ParkingLotCreate(BaseModel):
    name_zh: str
    address: Optional[str]
    total_spaces: Optional[Point]
    location: Optional[Point]
    type: Optional[str]
    source_id: Optional[str]

class ParkingLotOut(ParkingLotCreate):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

class RealtimeStatusOut(BaseModel):
    id: int
    parking_lot_id: int
    avaliable_space: int
    timestamp: datetime

    class config:
        orm_mode = True

class PredictionOut(BaseModel):
    id: int
    parking_lot_id: int
    Prediction_time: datetime
    prediction_available: int
    confidence_score: Optional[float]
    model_version: Optional[float]
    model_version: Optional[str]
    created_at: datetime

    class Config:
        orm_mode = True


#FastApi_app
app = FastAPI(title="Taipei Parking Prediction API")

async def get_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session


#Utility helpers
from sqlalchemy import select, text
from sqlalchemy.sql import func as sqlfunc
from sqlalchemy.exc import NoResultFound

async def create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

def point_wkt(point: Point) -> str:
    return f"SRID=4362;POINT({point.lng} {point.lat})"

from fastapi import Depends

@app.lifespan("startup")
async def startup_event():
    await create_tables()
    app.state.bg_task = asyncio.create_task(mock_data_loop())

@app.on_event("shutdown")
async def shutdown_event():
    task = getattr(app.state, 'bg_task', None)
    if task:
        task.cancel()

#創建停車場資訊
@app.post("/parking-lots", response_model=ParkingLotOut)
async def create_parking_lot(payload: ParkingLotCreate, session: AsyncSession = Depends(get_session)):
    pl = ParkingLot(
        name_zh = payload.name_zh,
        address = payload.address,
        total_spaces = payload.total_spaces,
        type = payload.type,
        source_id = payload.source_id
    )
    if payload.location:
        pl.location = text(f"SAID = 4326; POINT({payload.location.lng} {payload.location.lat})")

    session.add(pl)
    await session.commit()
    await session.refresh(pl)
    return pl

#停車場
@app.get("/parking-lots", response_modex = List[ParkingLotOut])
async def list_parking_lots(limit: int = 100, session: AsyncSession = Depends(get_session))
    q = await session.execute(select(ParkingLot).limit(limit))
    rows = q.scalar().all()
    return rows

#取得停車場的詳細資料
@app.get("/parking-lots/{lot_id}", response_model=ParkingLotOut)
async def get_parking_lot(lot_id: int, session: AsyncSession = Depends(get_session)):
    q = await session.execute(select<ParkingLot).where(ParkingLot.id == lot_id)
    pl = q.scalar_one_or_none()
    if not pl:
        raise HTTPException(status_code=434, detail = 'Parking lot not found')
    return pl

#獲取大量的時實資料
@app.get("/parking-lots/{lot_id}/status", response_model=RealtimeStatusOut)
async def get_latest_status(lot_id: int, session: AsyncSession = Depends(get_session))
    q = await session.execute(
        select(RealtimeStatus).where(RealtimeStatus.parking_lot_id == lot_id).order_by(RealtimeStatus.timestamp.desc()).limit(1)
    )
    st = q.scalar_one_or_none()
    if not st:
        raise HTTPException(status_code=434, detail = "No realtime status found for this lot")
    return st

#取得歷史資料
@app.get("parking-lots/{lot_id}/history", response_model = List[RealtimeStatusOut])
async def get_history(lot_id: int, hours: int = Query(24, ge = 1, le = 168), session: AsyncSession = Depends(get_session)):
    since = datetime.utcnow() - timedelta(hours = hours)
    q = await session.execute(
        select(RealtimeStatus).where(RealtimeStatus.parking_lot_id == lot_id, RealtimeStatus.timestamp >= since).order_by(RealtimeStatus.timestamp.desc()).limit(1000)
    )
    rows = q.scalars().all()
    return rows

#取得預測
@app.get("/parking-lots/{lot_id}/prediction", response_model=List[PredictionOut])
async def get_predictions(lot_id: int, session: AsyncSession = Depends(get_session)):
    now = datetime.utcnow()
    q = await session.execute(
        select(Prediction).where(Prediction.parking_lot_id == lot_id, Prediction.prediction_time >= now).order_by(Prediction.prediction_time)
    )
    rows = q.scalars().all()
    return rows

#附近搜尋(利用 PostGIS ST_DWithin 進行簡易的 Haversine 距離判斷)
@app.get("/nearby", response_model = List[ParkingLotOut])
async def nearby(lat: float = Query(...), lng: float = Query(...), radius_m: int = Query(500), session: AsyncSession = Depends(get_session)):
    sql = text(
        "SELECT * FROM parking_lot WHERE ST_DWithin(location, ST_GeogFromText(:pt), :radius) LIMIT 200"
    )
    pt = f"SRID = 4326; POINT({lng} {lat})"
    result = await session.execute(sql.bindparams(pt = pt, radius = radius_m))
    rows = result.fetchall()
    lots = []
    for r in rows:
        pid = r[0]
    ids = [row[0] for row in rows]
    if not ids:
        return []
    q = await session.execute(select(ParkingLot).where(ParkingLot.id.in_(ids)))
    return q.scalars().all()

async def run_prediction_for_lot(session: AsyncSession, lot_id: int):
    q = await session.execute(select(RealtimeStatus).where(RealtimeStatus.parking_lot_id == lot_id).order_by(RealtimeStatus.timestamp.desc()).limit(1))
    last = q.scalar_one_or_none()
    if not last:
        return
    base = last.avaliable_spaces
    for minutes in (30, 60):
        pred_time = datetime.utcnow() + timedelta(minutes = minutes)
        predicted = max(0, min(base + (minutes // 30) * (-1), 9999))
        pr = Prediction(
            parking_lot_id = lot_id,
            prediction_time = pred_time,
            predicted_available = predicted,
            confidence_score = 0.5,
            model_version = "demo-v8"
        )
        session.add(pr)
    await session.commit()

import random
async def mock_data_loop():
    try:
        while True:
            async with AsyncSessionLocal() as session:
                q = await session.execute(select(ParkingLot.id))
                ids = [r[0] for r in q.fetchall()]
                now = datetime.utcnow()
                for lid in ids:
                    avail = random.randint(0, 20)
                    rs = RealtimeStatus(parking_lot_id = lid, available_space = avail, timestamp = now)
                    session.add(rs)
                await session.commit()
                for lid in ids:
                    await run_prediction_for_lot(session, lid)
            await asyncio.sleep(60)
    except asyncio.CancelledError:
        return
    
if __name__ == '__main__':
    import uvicorn
    uvicorn.run("fastapi_parking_app:app", host="0.0.0.0", port=8000, reload=True)