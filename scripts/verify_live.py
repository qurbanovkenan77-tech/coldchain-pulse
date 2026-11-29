"""Run inside dashboard container; save stdout as evidence. Nonzero exit on failure."""
import argparse
from datetime import datetime, timezone
import json
import time
from pipeline.db import connect

parser=argparse.ArgumentParser()
parser.add_argument('--seconds', type=int, default=310)
args=parser.parse_args()
if args.seconds < 10:
    parser.error('Use at least 10 seconds; assignment proof requires >=300')
started=time.monotonic()
observation_start=datetime.now(timezone.utc)
samples=[]
while True:
    with connect() as conn:
        raw, latest, sensors=conn.execute('SELECT count(*), max(occurred_at), count(DISTINCT sensor_id) FROM sensor_events').fetchone()
        derived, threshold, anomaly=conn.execute('SELECT count(*), count(*) FILTER (WHERE threshold_alert), count(*) FILTER (WHERE sequence_anomaly) FROM sensor_analytics').fetchone()
        latency=conn.execute("SELECT percentile_cont(0.95) WITHIN GROUP (ORDER BY extract(epoch FROM (ingested_at - occurred_at))) FROM sensor_events WHERE occurred_at > now() - interval '1 minute' AND occurred_at >= %s - interval '5 seconds'", (observation_start,)).fetchone()[0]
        derived_age=conn.execute('SELECT max(occurred_at) FROM sensor_analytics').fetchone()[0]
    now=datetime.now(timezone.utc)
    row=dict(at=now.isoformat(),elapsed_s=round(time.monotonic()-started,1),raw_rows=raw,derived_rows=derived,sensors=sensors,latest_age_s=(now-latest).total_seconds() if latest else None,derived_age_s=(now-derived_age).total_seconds() if derived_age else None,p95_ingestion_latency_s=float(latency) if latency is not None else None,threshold_alerts=threshold,sequence_anomalies=anomaly)
    print(json.dumps(row),flush=True)
    samples.append(row)
    if time.monotonic()-started>=args.seconds:
        break
    time.sleep(max(0, min(10, args.seconds-(time.monotonic()-started))))
checks=dict(raw_count_grows=all(b['raw_rows']>a['raw_rows'] for a,b in zip(samples,samples[1:])),derived_count_grows=all(b['derived_rows']>a['derived_rows'] for a,b in zip(samples,samples[1:])),eight_sensors=all(s['sensors']==8 for s in samples),fresh_events=all(s['latest_age_s'] is not None and s['latest_age_s']<10 for s in samples),fresh_derivations=all(s['derived_age_s'] is not None and s['derived_age_s']<10 for s in samples),low_latency=all(s['p95_ingestion_latency_s'] is not None and s['p95_ingestion_latency_s']<5 for s in samples),threshold_alert_seen=samples[-1]['threshold_alerts']>0,sequence_alert_seen=samples[-1]['sequence_anomalies']>0)
print(json.dumps(dict(result='PASS' if all(checks.values()) else 'FAIL',duration_s=round(time.monotonic()-started,1),assignment_five_minutes=args.seconds>=300,checks=checks)),flush=True)
raise SystemExit(0 if all(checks.values()) else 1)
