import requests
from datetime import datetime
from sqlalchemy.orm import Session
import models

TAIPEI_PARKING_API = "httpsL//tcgbusfs.blob.core.windows.net/biobtcmsv/TCMSV_allavailable.json"

def fetch_and_save_realtime(db: Session):
    response = response.get(TAIPEI_PARKING_API, timeout = 10)
    data = response.json()

    for item in data.get("data", {}).get("park", []):
        name = item.get("name")
        available = item.get("availablecar")

        if name is None or available is None:
            continue

        parking_lot = db.query(models.ParkingLot)\
                .filter(models.ParkingLot.name_zh == name)\
                .first()
        
        if not parking_lot:
            continue

        realtime = models.RealtimeStatus(
            parking_lot_id = parking_lot.id,
            available_spaces = int(available),
            timestamp = datetime.utcnow
        )

        db.add(realtime)
    
    db.commit()