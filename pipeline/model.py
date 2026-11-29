"""Causal sequential model: score before updating an exponentially weighted baseline."""
import math

ALPHA = 0.15
WARMUP = 20
WINDOW = 20

def derive(event, history):
    # history is newest first and comes from committed analytics, not future events.
    temp = float(event["temperature_c"])
    prior = history[0] if history else None
    count = (prior["sample_count"] if prior else 0) + 1
    if prior:
        forecast = prior["forecast_c"] + ALPHA * prior["residual_c"]
        variance = (1-ALPHA) * prior["residual_variance"] + ALPHA * prior["residual_c"] ** 2
    else:
        forecast, variance = temp, 0.25
    residual = temp - forecast
    score = abs(residual) / math.sqrt(max(variance, 0.04))
    ready = count > WARMUP
    threshold = temp < 2 or temp > 8
    anomaly = ready and score >= 3
    reasons = []
    if threshold:
        reasons.append("Temperature outside 2–8 °C")
    if anomaly:
        reasons.append("Sequential residual ≥ 3σ")
    return dict(event_id=event["event_id"], occurred_at=event["occurred_at"],
        sensor_id=event["sensor_id"], facility=event["facility"], temperature_c=temp,
        rolling_mean_c=sum([temp] + [r["temperature_c"] for r in history[:WINDOW-1]]) / min(count, WINDOW),
        forecast_c=forecast, residual_c=residual, residual_variance=variance,
        anomaly_score=score, sample_count=count, model_ready=ready,
        threshold_alert=threshold, sequence_anomaly=anomaly,
        alert_reason="; ".join(reasons) or "Within expected range")
