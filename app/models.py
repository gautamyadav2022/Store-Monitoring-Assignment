from sqlalchemy import Column, Integer, String, DateTime, Time
from .db import Base

class StoreStatus(Base):
    __tablename__ = "store_status"
    id = Column(Integer, primary_key=True)
    store_id = Column(String, index=True, nullable=False)
    status = Column(String, nullable=False)
    timestamp_utc = Column(DateTime, index=True, nullable=False)

class MenuHours(Base):
    __tablename__ = "menu_hours"
    id = Column(Integer, primary_key=True)
    store_id = Column(String, index=True, nullable=False)
    dayOfWeek = Column(Integer, index=True, nullable=False)
    start_time_local = Column(Time, nullable=False)
    end_time_local = Column(Time, nullable=False)

class StoreTimezone(Base):
    __tablename__ = "store_timezone"
    id = Column(Integer, primary_key=True)
    store_id = Column(String, index=True, nullable=False, unique=True)
    timezone_str = Column(String, nullable=False)

class ReportJob(Base):
    __tablename__ = "report_job"
    id = Column(Integer, primary_key=True)
    report_id = Column(String, index=True, unique=True, nullable=False)
    status = Column(String, nullable=False)
    csv_path = Column(String, nullable=True)
