import os
import statistics
from datetime import datetime, timezone

from fastapi import FastAPI, Depends
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import create_engine, String, Float, Boolean, DateTime, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./sensors.db")
TEMP_THRESHOLD = float(os.getenv("TEMP_THRESHOLD", "090"))
Z_LIMIT = 3.0

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


class Reading(Base):
    __tablename__ = "readings"
    id: Mapped[int] = mapped_column(primary_key=True)
    sensor_id: Mapped[str] = mapped_column(String(50), index=True)
    temp_c: Mapped[float] = mapped_column(Float)
    vibration: Mapped[float] = mapped_column(Float)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False)
    reason: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


Base.metadata.create_all(engine)


class ReadingIn(BaseModel):
    sensor_id: str = Field(min_length=1, max_length=50)
    temp_c: float = Field(ge=-50, le=200)
    vibration: float = Field(ge=0)


class ReadingOut(ReadingIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_anomaly: bool
    reason: str | None = None


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_anomaly(db: Session, sensor_id: str, temp: float):
    if temp > TEMP_THRESHOLD:
        return True, f"temp above {TEMP_THRESHOLD}"
    history = db.scalars(select(Reading.temp_c).where(Reading.sensor_id == sensor_id)).all()
    if len(history) >= 10:
        mean, stdev = statistics.mean(history), statistics.stdev(history)
        if stdev > 0:
            z = (temp - mean) / stdev
            if abs(z) > Z_LIMIT:
                return True, f"z-score {z:.1f}"
    return False, None


app = FastAPI(title="sensor-api")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/reading", response_model=ReadingOut, status_code=201)
def create_reading(payload: ReadingIn, db: Session = Depends(get_db)):
    is_anom, reason = check_anomaly(db, payload.sensor_id, payload.temp_c)
    r = Reading(**payload.model_dump(), is_anomaly=is_anom, reason=reason)
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


@app.get("/anomalies", response_model=list[ReadingOut])
def list_anomalies(sensor_id: str | None = None, limit: int = 50, db: Session = Depends(get_db)):
    q = select(Reading).where(Reading.is_anomaly.is_(True))
    if sensor_id:
        q = q.where(Reading.sensor_id == sensor_id)
    return db.scalars(q.order_by(Reading.id.desc()).limit(limit)).all()
