from fastapi import FastAPI, BackgroundTasks, HTTPException, Depends
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy.orm import Session
import uuid, os

from .db import SessionLocal, engine
from .models import Base, ReportJob
from .reportlogic import make_report

# Ensure tables exist
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Store Monitoring API")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def home():
    return {"message":"Store Monitoring API is running!"}

@app.post("/trigger_report")
def trigger_report(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    r_id=str(uuid.uuid4())
    job=ReportJob(report_id=r_id,status="queued",csv_path=None)
    db.add(job)
    db.commit()
    background_tasks.add_task(make_report,r_id)
    return {"report_id": r_id}

@app.get("/get_report")
def get_report(report_id:str, db: Session = Depends(get_db)):
    job = db.query(ReportJob).filter(ReportJob.report_id==report_id).first()
    if not job: raise HTTPException(status_code=404, detail="unknown report_id")
    if job.status in ("queued","running"): return PlainTextResponse("Running")
    if job.status=="failed": raise HTTPException(status_code=500,detail="report failed")
    if not job.csv_path or not os.path.exists(job.csv_path): raise HTTPException(status_code=404,detail="missing csv")
    return FileResponse(job.csv_path, media_type="text/csv", filename=os.path.basename(job.csv_path),
                        headers={"X-Report-Status":"Complete"})
