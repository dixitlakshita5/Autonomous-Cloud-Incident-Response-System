from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Metric, Incident, TimelineEvent, RecoveryAction

# A two-window detector: high latency is incident-worthy only after consecutive breaches.
# A short single spike is recorded as a warning and does not trigger recovery.
THRESHOLD_MS = 500.0

def record_metric(db: Session, service: str, name: str, value: float, recorded_at=None):
    m = Metric(service=service, name=name, value=value, recorded_at=recorded_at or datetime.now(timezone.utc))
    db.add(m); db.flush()
    if name == "latency_ms":
        recent = list(db.scalars(select(Metric).where(Metric.service == service, Metric.name == name).order_by(Metric.id.desc()).limit(2)))
        active = db.scalar(select(Incident).where(Incident.service == service, Incident.status == "open").order_by(Incident.id.desc()))
        if value > THRESHOLD_MS and len(recent) >= 2 and all(x.value > THRESHOLD_MS for x in recent):
            if not active:
                active = Incident(service=service, severity="high", summary=f"Sustained latency breach: {value:.0f} ms (threshold {THRESHOLD_MS:.0f} ms)")
                db.add(active); db.flush()
                db.add(TimelineEvent(incident_id=active.id, event_type="detected", message="Two consecutive latency samples exceeded threshold", details={"threshold_ms": THRESHOLD_MS, "observed_ms": value}))
                recover(db, active, service)
            m.incident_id = active.id
        elif active and value <= THRESHOLD_MS:
            m.incident_id = active.id
            # Two healthy samples close the incident; the first only enters the timeline.
            healthy = list(db.scalars(select(Metric).where(Metric.service == service, Metric.name == name, Metric.value <= THRESHOLD_MS).order_by(Metric.id.desc()).limit(2)))
            db.add(TimelineEvent(incident_id=active.id, event_type="recovery_check", message="Healthy latency sample received", details={"observed_ms": value}))
            if len(healthy) == 2:
                active.status = "resolved"; active.resolved_at = datetime.now(timezone.utc)
                db.add(TimelineEvent(incident_id=active.id, event_type="resolved", message="Service returned below threshold for two samples", details={"healthy_samples": [x.value for x in healthy]}))
    db.commit(); db.refresh(m)
    return m

def recover(db: Session, incident: Incident, service: str):
    # Demo action is recorded and changes simulated target state; adapters are safe to replace with cloud SDK calls.
    result = {"simulated": True, "service": service, "replicas_before": 1, "replicas_after": 2, "health_check": "passed"}
    action = RecoveryAction(incident_id=incident.id, action="scale_out", status="completed", result=result)
    db.add(action)
    db.add(TimelineEvent(incident_id=incident.id, event_type="recovery_action", message="Executed predefined scale_out action", details=result))
