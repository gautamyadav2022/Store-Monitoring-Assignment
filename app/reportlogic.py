import os, csv
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import select, func
from .models import StoreStatus, MenuHours, StoreTimezone
from .db import SessionLocal

def parse_window(ts_max):
    if ts_max is None:
        now = datetime.now(timezone.utc)
    else:
        try:
            now = ts_max.replace(tzinfo=timezone.utc)
        except Exception:
            now = ts_max.astimezone(timezone.utc)
    return now, now - timedelta(hours=1), now - timedelta(days=1), now - timedelta(days=7)

def store_ids(session):
    q = session.execute(select(StoreStatus.store_id).distinct())
    return [r[0] for r in q.all()]

def tz_for(session, store_id):
    r = session.execute(select(StoreTimezone.timezone_str).where(StoreTimezone.store_id==store_id)).first()
    return r[0] if r else "America/Chicago"

def hours_for(session, store_id):
    rows = session.execute(
        select(MenuHours.dayOfWeek, MenuHours.start_time_local, MenuHours.end_time_local)
        .where(MenuHours.store_id==store_id)
    ).all()
    if rows:
        return [(d, s, e) for d, s, e in rows]
    return [(d, time(0,0,0), time(23,59,59)) for d in range(7)]

def polls_for(session, store_id):
    rows = session.execute(
        select(StoreStatus.timestamp_utc, StoreStatus.status)
        .where(StoreStatus.store_id==store_id)
        .order_by(StoreStatus.timestamp_utc)
    ).all()
    out = []
    for ts, st in rows:
        if ts is None: 
            continue
        try: ts_utc = ts.replace(tzinfo=timezone.utc)
        except Exception: ts_utc = ts.astimezone(timezone.utc)
        out.append((ts_utc, st))
    return out

def step_segments(events, a, b):
    if not events: return [(a,b,"inactive")]
    ev = sorted(events, key=lambda x:x[0])
    idx=0
    while idx+1 < len(ev) and ev[idx+1][0]<=a: idx+=1
    cur = ev[idx][1] if ev[0][0]<=a else ev[0][1]
    t0=a
    out=[]
    for ts,st in ev:
        if ts<=a: continue
        if ts>=b: break
        out.append((t0,ts,cur))
        cur=st
        t0=ts
    if t0<b: out.append((t0,b,cur))
    return out

def local_business_windows(tz, rules, a, b):
    start_local = a.astimezone(tz).date()
    end_local = b.astimezone(tz).date()
    out=[]
    d = start_local
    one = timedelta(days=1)
    while d <= end_local:
        dow = d.weekday()
        for rd, s, e in rules:
            if rd != dow: continue
            start_dt = datetime.combine(d, s, tzinfo=tz)
            end_dt = datetime.combine(d + one if e<=s else d, e, tzinfo=tz)
            u0, u1 = start_dt.astimezone(timezone.utc), end_dt.astimezone(timezone.utc)
            lo, hi = max(a,u0), min(b,u1)
            if lo<hi: out.append((lo,hi))
        d+=one
    return out

def calc_for_range(session, store_id, a, b):
    tz = ZoneInfo(tz_for(session, store_id))
    rules = hours_for(session, store_id)
    windows = local_business_windows(tz,rules,a,b)
    events = polls_for(session, store_id)
    up=0.0; down=0.0
    for w0,w1 in windows:
        segs=step_segments(events,w0,w1)
        for s0,s1,st in segs:
            sec=(s1-s0).total_seconds()
            if str(st).lower()=="active": up+=sec
            else: down+=sec
    return up, down

def build_csv(session, path):
    max_ts_row = session.execute(select(func.max(StoreStatus.timestamp_utc))).first()
    ts_max = max_ts_row[0] if max_ts_row else None
    now,h1,d1,w1 = parse_window(ts_max)
    rows=[]
    for sid in store_ids(session):
        up_h,dn_h = calc_for_range(session,sid,h1,now)
        up_d,dn_d = calc_for_range(session,sid,d1,now)
        up_w,dn_w = calc_for_range(session,sid,w1,now)
        rows.append({
            "store_id": sid,
            "uptime_last_hour": round(up_h/60,2),
            "uptime_last_day": round(up_d/3600,2),
            "uptime_last_week": round(up_w/3600,2),
            "downtime_last_hour": round(dn_h/60,2),
            "downtime_last_day": round(dn_d/3600,2),
            "downtime_last_week": round(dn_w/3600,2),
        })
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path,"w",newline="") as f:
        fieldnames=["store_id","uptime_last_hour","uptime_last_day","uptime_last_week",
                    "downtime_last_hour","downtime_last_day","downtime_last_week"]
        w=csv.DictWriter(f,fieldnames=fieldnames)
        w.writeheader()
        for r in rows: w.writerow(r)
    return path

def make_report(report_id:str):
    from .models import ReportJob
    session = SessionLocal()
    try:
        job = session.execute(select(ReportJob).where(ReportJob.report_id==report_id)).scalar_one()
        job.status="running"
        session.commit()
        path=f"reports/{report_id}.csv"
        build_csv(session,path)
        job.status="done"
        job.csv_path=path
        session.commit()
    except Exception as e:
        job=session.execute(select(ReportJob).where(ReportJob.report_id==report_id)).scalar_one_or_none()
        if job: job.status="failed"; session.commit()
        os.makedirs("reports", exist_ok=True)
        with open("reports/error.log","a") as fh: fh.write(f"{report_id} error: {repr(e)}\n")
        raise
    finally:
        session.close()
