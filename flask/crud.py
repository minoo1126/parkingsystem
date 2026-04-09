from sqlalchemy.orm import Session
import models, schemas

def create_parking_lot(db: Session, data: schemas.ParkingLotCreate):
    parking_lot = models.ParkingLot(**data.dict())
    db.add(parking_lot)
    db.commit()
    db.refresh(parking_lot)
    return parking_lot

def get_parking_lots(db: Session):
    return db.query(models.ParkingLot).all()