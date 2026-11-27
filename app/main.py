import logging
from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.database import Base, engine, get_db
from app.models import Metric, Incident, TimelineEvent, RecoveryAction
from app.schemas import MetricIn, MetricOut, IncidentOut, EventOut, LoginIn
from app.engine import record_metric, THRESHOLD_MS
from app.security import login, require_operator, verify_api_key

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("incident-response")
Base.metadata.create_all(bind=engine)
app = FastAPI(title="Autonomous Cloud Incident Response", version="1.0.0", description="Metric-driven incident detection, automated recovery and incident timeline.")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def dashboard(): return FileResponse("static/index.html")
@app.get("/health")
def health(): return {"status":"ok", "database":"connected"}
@app.post("/api/v1/auth/token")
def token(body: LoginIn): return {"access_token": login(body.username, body.password), "token_type":"bearer", "expires_in":28800}
@app.post("/api/v1/metrics", response_model=MetricOut, status_code=201)
def ingest(body: MetricIn, x_api_key: str | None = Header(default=None, alias="X-API-Key"), db: Session = Depends(get_db)):
    verify_api_key(x_api_key)
    metric = record_metric(db, body.service, body.name, body.value, body.recorded_at)
    log.info("metric_ingested service=%s name=%s value=%s incident=%s", body.service, body.name, body.value, metric.incident_id)
    return metric
@app.get("/api/v1/metrics", response_model=list[MetricOut])
def list_metrics(service: str | None = None, limit: int = 100, db: Session = Depends(get_db), _=Depends(require_operator)):
    q = select(Metric).order_by(Metric.id.desc()).limit(min(max(limit,1),500))
    if service: q = q.where(Metric.service == service)
    return list(db.scalars(q))
@app.get("/api/v1/incidents", response_model=list[IncidentOut])
def incidents(status: str | None = None, db: Session = Depends(get_db), _=Depends(require_operator)):
    q = select(Incident).order_by(Incident.id.desc())
    if status: q = q.where(Incident.status == status)
    return list(db.scalars(q))
@app.get("/api/v1/incidents/{incident_id}/timeline", response_model=list[EventOut])
def timeline(incident_id: int, db: Session = Depends(get_db), _=Depends(require_operator)):
    if not db.get(Incident, incident_id): raise HTTPException(404, "Incident not found")
    return list(db.scalars(select(TimelineEvent).where(TimelineEvent.incident_id == incident_id).order_by(TimelineEvent.id)))
@app.post("/api/v1/incidents/{incident_id}/resolve", response_model=IncidentOut)
def resolve(incident_id: int, db: Session = Depends(get_db), _=Depends(require_operator)):
    incident = db.get(Incident, incident_id)
    if not incident: raise HTTPException(404, "Incident not found")
    if incident.status == "open":
        incident.status="resolved"; incident.resolved_at=datetime.now(timezone.utc)
        db.add(TimelineEvent(incident_id=incident.id, event_type="operator_resolved", message="Incident manually resolved by operator", details={}))
        db.commit(); db.refresh(incident); log.info("incident_resolved id=%s actor=operator", incident.id)
    return incident
@app.get("/api/v1/metrics/summary")
def summary(db: Session = Depends(get_db), _=Depends(require_operator)):
    total = db.scalar(select(func.count(Metric.id))) or 0
    avg = db.scalar(select(func.avg(Metric.value)).where(Metric.name == "latency_ms")) or 0
    opened = db.scalar(select(func.count(Incident.id)).where(Incident.status == "open")) or 0
    return {"samples_total":total,"latency_avg_ms":round(avg,2),"open_incidents":opened,"latency_threshold_ms":THRESHOLD_MS}
@app.get("/api/v1/actions")
def actions(db: Session = Depends(get_db), _=Depends(require_operator)):
    return [{"id":a.id,"incident_id":a.incident_id,"action":a.action,"status":a.status,"result":a.result,"created_at":a.created_at} for a in db.scalars(select(RecoveryAction).order_by(RecoveryAction.id.desc()).limit(100))]
