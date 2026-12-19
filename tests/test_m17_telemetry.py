import unittest
from pwagig0.m17_telemetry import measure

class TelemetryTests(unittest.TestCase):
    def test_measure(self):
        rows=[]
        value=object()
        self.assertIs(measure(rows,"test",lambda:value),value)
        self.assertEqual(rows[0]["arm"],"test")
        for key in ("elapsed_ns","cpu_ns","process_peak_rss_bytes"):
            self.assertGreaterEqual(rows[0][key],0)
