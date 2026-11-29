import os
import unittest
from streamlit.testing.v1 import AppTest

@unittest.skipUnless(os.getenv('RUN_DB_TESTS')=='1','Requires live pipeline database')
class DashboardTests(unittest.TestCase):
    def test_live_dashboard_renders_metrics_and_charts(self):
        app=AppTest.from_file('dashboard.py',default_timeout=30).run()
        self.assertEqual(len(app.exception),0)
        self.assertEqual(len(app.metric),4)
        self.assertGreaterEqual(len(app.get('arrow_vega_lite_chart')),5)
        self.assertGreaterEqual(len(app.dataframe),1)
