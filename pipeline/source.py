"""Stateful, correlated synthetic refrigerated-storage telemetry (not real observations)."""
from datetime import datetime, timezone
import math
import random
import uuid

class ColdChainSource:
    def __init__(self, seed=77):
        self.rng = random.Random(seed)
        self.temperatures = [4.0 + i * 0.12 for i in range(8)]
        self.tick = 0

    def batch(self):
        self.tick += 1
        phase = self.tick % 120
        now = datetime.now(timezone.utc).isoformat()
        events = []
        for i in range(8):
            door = i == 2 and 30 <= phase < 38
            failure = i == 5 and 55 <= phase < 85
            scenario = "compressor_failure" if failure else "door_open" if door else "normal"
            baseline = 4.2 + 0.25 * math.sin(self.tick / 15 + i)
            target = 11.5 if failure else 8.5 if door else baseline
            temp = self.temperatures[i] + 0.22 * (target - self.temperatures[i]) + self.rng.gauss(0, 0.12)
            self.temperatures[i] = temp
            events.append(dict(event_id=str(uuid.uuid4()), occurred_at=now,
                sensor_id=f"CC-{i+1:02d}", facility=["North depot", "Harbor depot"][i // 4],
                cargo_type="Fresh produce" if i % 2 else "Dairy",
                temperature_c=round(temp, 3), humidity_pct=round(max(35, min(95, self.rng.gauss(72 if door else 65, 2))), 2),
                door_open=door, battery_pct=round(max(10, 98 - self.tick * 0.0005 - i * 0.6), 2), scenario=scenario))
        return events
