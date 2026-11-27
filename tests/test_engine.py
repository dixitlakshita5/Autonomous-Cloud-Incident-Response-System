from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.engine import record_metric
from app.models import Incident, TimelineEvent, RecoveryAction, Metric


def session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread":False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return Session(engine)

def test_single_spike_does_not_open_incident():
    db=session(); record_metric(db,"checkout","latency_ms",900)
    assert db.scalar(select(Incident)) is None

def test_two_consecutive_spikes_open_and_recover_once():
    db=session(); record_metric(db,"checkout","latency_ms",900); record_metric(db,"checkout","latency_ms",950)
    incident=db.scalar(select(Incident)); assert incident and incident.status=="open"
    assert db.scalar(select(RecoveryAction)).action=="scale_out"
    assert len(list(db.scalars(select(TimelineEvent).where(TimelineEvent.incident_id==incident.id))))==2
    record_metric(db,"checkout","latency_ms",920)
    assert len(list(db.scalars(select(RecoveryAction))))==1

def test_two_healthy_samples_resolve_incident():
    db=session()
    for v in (900,950,120,130): record_metric(db,"checkout","latency_ms",v)
    incident=db.scalar(select(Incident)); assert incident.status=="resolved"
    assert incident.resolved_at is not None

def test_recovery_is_per_service():
    db=session(); record_metric(db,"a","latency_ms",900); record_metric(db,"b","latency_ms",950)
    assert db.scalar(select(Incident)) is None
    record_metric(db,"a","latency_ms",901)
    assert len(list(db.scalars(select(Incident))))==1

def test_non_latency_metrics_are_stored_without_incidents():
    db=session(); metric=record_metric(db,"checkout","cpu_pct",99)
    assert metric.id==1 and db.scalar(select(Incident)) is None
