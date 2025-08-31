import sys, os, pandas as pd
from datetime import datetime, time
from sqlalchemy import insert
from app.db import SessionLocal, Base, engine
from app.models import StoreStatus, MenuHours, StoreTimezone

def parse_ts(x):
    if pd.isna(x): return None
    s=str(x).strip().replace("UTC","").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S.%f","%Y-%m-%d %H:%M:%S","%Y-%m-%dT%H:%M:%S"):
        try: return datetime.strptime(s,fmt)
        except: continue
    try: return datetime.fromisoformat(s)
    except: return None

def parse_time(time_str):
    if pd.isna(time_str): return None
    parts=time_str.split(":")
    try: return time(int(parts[0]),int(parts[1]),int(parts[2]) if len(parts)>2 else 0)
    except: return None

def load_csvs(folder):
    Base.metadata.create_all(bind=engine)
    session=SessionLocal()
    try:
        st_path=os.path.join(folder,"store_status.csv")
        mh_path=os.path.join(folder,"menu_hours.csv")
        tz_path=os.path.join(folder,"timezones.csv")
        if not os.path.exists(st_path): raise SystemExit(f"missing {st_path}")

        st=pd.read_csv(st_path)
        if "timestamp" in st.columns and "timestamp_utc" not in st.columns: st.rename(columns={"timestamp":"timestamp_utc"}, inplace=True)
        st["timestamp_utc"]=st["timestamp_utc"].apply(parse_ts)
        st=st.dropna(subset=["timestamp_utc"])
        session.execute(insert(StoreStatus), st[["store_id","status","timestamp_utc"]].to_dict(orient="records"))

        if os.path.exists(mh_path):
            mh=pd.read_csv(mh_path)
            mh["start_time_local"]=mh["start_time_local"].apply(parse_time)
            mh["end_time_local"]=mh["end_time_local"].apply(parse_time)
            mh=mh.dropna(subset=["start_time_local","end_time_local"])
            recs=mh.to_dict(orient="records")
            if recs: session.execute(insert(MenuHours), recs)

        if os.path.exists(tz_path):
            tz=pd.read_csv(tz_path)
            recs=tz.to_dict(orient="records")
            if recs: session.execute(insert(StoreTimezone), recs)

        session.commit()
        print("Data loaded successfully")
    except Exception as e:
        print(f"Error loading data: {e}")
        session.rollback()
    finally:
        session.close()

if __name__=="__main__":
    if len(sys.argv)!=2:
        print("Usage: python seed.py <csv-folder>")
        sys.exit(1)
    load_csvs(sys.argv[1])
