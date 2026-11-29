"""Synthetic evaluation; scenario labels are used only by this evaluation."""
import json
from pipeline.source import ColdChainSource
from pipeline.model import derive

source=ColdChainSource(seed=77)
histories={}
incidents=[]
active={}
normal_count=normal_flags=0
for tick in range(1200):
    for event in source.batch():
        sensor=event['sensor_id']
        history=histories.setdefault(sensor,[])
        result=derive(event,history)
        history.insert(0,result)
        del history[19:]
        if event['scenario']!='normal':
            if sensor not in active:
                active[sensor]=dict(start=tick,sequence=None,threshold=None)
                incidents.append(active[sensor])
            item=active[sensor]
            if result['sequence_anomaly'] and item['sequence'] is None:
                item['sequence']=tick
            if result['threshold_alert'] and item['threshold'] is None:
                item['threshold']=tick
        else:
            active.pop(sensor,None)
            if result['model_ready']:
                normal_count+=1
                normal_flags+=int(result['sequence_anomaly'])
detected=[i for i in incidents if i['sequence'] is not None]
lead=[i['threshold']-i['sequence'] for i in detected if i['threshold'] is not None]
print(json.dumps(dict(seed=77,cycles=10,events=9600,incidents=len(incidents),incidents_with_sequence_alert=len(detected),median_detection_delay_batches=sorted(i['sequence']-i['start'] for i in detected)[len(detected)//2],incidents_sequence_precedes_threshold=sum(x>0 for x in lead),incidents_with_both_alert_types=len(lead),normal_readings_after_warmup=normal_count,sequence_alerts_on_normal_labels=normal_flags,normal_label_alert_rate=normal_flags/normal_count,notes='Normal labels include post-incident recovery. Seeded synthetic results do not estimate real-world accuracy.'),indent=2))
