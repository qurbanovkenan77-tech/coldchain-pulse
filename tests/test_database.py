"""Opt-in real PostgreSQL replay test; run inside an app container."""
import os
import unittest
from psycopg.rows import dict_row
from pipeline.db import connect
from pipeline.source import ColdChainSource
from pipeline.consumer import store_raw, store_analysis

@unittest.skipUnless(os.getenv('RUN_DB_TESTS')=='1','Set RUN_DB_TESTS=1 against the test database')
class ReplayTests(unittest.TestCase):
    def test_replaying_id_does_not_duplicate_or_advance_model(self):
        events=ColdChainSource().batch()[:2]
        for e in events:
            e['sensor_id']='TEST-'+e['event_id']
        with connect() as conn:
            conn.row_factory=dict_row
            try:
                for e in events:
                    for _ in range(2):
                        with conn.transaction():
                            store_raw(conn,e)
                            store_analysis(conn,e)
                for e in events:
                    self.assertEqual(conn.execute('SELECT count(*) AS n FROM sensor_events WHERE event_id=%s',(e['event_id'],)).fetchone()['n'],1)
                    self.assertEqual(conn.execute('SELECT sample_count FROM sensor_analytics WHERE event_id=%s',(e['event_id'],)).fetchone()['sample_count'],1)
                conn.commit()
            finally:
                for e in events:
                    conn.execute('DELETE FROM sensor_events WHERE event_id=%s',(e['event_id'],))
                    conn.execute('DELETE FROM sensor_analytics WHERE event_id=%s',(e['event_id'],))
                conn.commit()
