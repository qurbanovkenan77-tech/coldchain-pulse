import unittest
from pipeline.model import derive
from pipeline.source import ColdChainSource

class SourceTests(unittest.TestCase):
    def test_long_stream_is_unique_and_has_realistic_incidents(self):
        source=ColdChainSource()
        events=[event for _ in range(180) for event in source.batch()]
        self.assertEqual(len(events), len({e['event_id'] for e in events}))
        self.assertTrue(all(len(e)==10 and 0<=e['humidity_pct']<=100 for e in events))
        self.assertTrue(any(e['scenario']=='compressor_failure' and e['temperature_c']>8 for e in events))
        self.assertTrue(any(e['door_open'] for e in events))

class ModelTests(unittest.TestCase):
    def setUp(self):
        self.event=ColdChainSource().batch()[0]
    def reading(self,temp,history):
        return derive(dict(self.event,temperature_c=temp),history)
    def test_warmup_causal_prediction_spike_and_recovery(self):
        history=[]
        for _ in range(25):
            r=self.reading(4,history)
            self.assertFalse(r['sequence_anomaly'])
            history.insert(0,r)
        r=self.reading(7,history)
        self.assertAlmostEqual(r['forecast_c'],4)
        self.assertTrue(r['sequence_anomaly'])
        self.assertFalse(r['threshold_alert'])
        self.assertAlmostEqual(r['rolling_mean_c'],4.15)
        history.insert(0,r)
        for _ in range(80):
            r=self.reading(4,history)
            history.insert(0,r)
        self.assertFalse(r['sequence_anomaly'])
    def test_threshold_in_warmup(self):
        r=self.reading(9,[])
        self.assertTrue(r['threshold_alert'])
        self.assertFalse(r['model_ready'])
        self.assertFalse(r['sequence_anomaly'])
    def test_generated_sequence_detects_incident(self):
        source=ColdChainSource()
        history=[]
        flagged=[]
        for _ in range(120):
            e=source.batch()[5]
            r=derive(e,history)
            history.insert(0,r)
            if r['sequence_anomaly']:
                flagged.append(e)
        self.assertTrue(any(e['scenario']=='compressor_failure' for e in flagged))

if __name__=='__main__':
    unittest.main()
