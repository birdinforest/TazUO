import json
from pathlib import Path
import tempfile
import unittest

import uo_patrol_events as gate


class EventTests(unittest.TestCase):
    def setUp(self):
        self.store = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.store / "queue-0123456789abcdef.json"

    def put(self, *alerts, finished=False, pid=1, check=100):
        self.path.write_text(json.dumps(dict(pid=pid, started="start", checkedAt=check,
                                            finished=finished, report=dict(alerts=alerts))))

    def claim(self, now=100):
        return gate.events("claim", store=self.store, now=now)

    def test_no_idle_wake(self):
        self.put()
        self.assertFalse(self.claim())
        self.put("返工失败 2 件", "暂缓 1 件")
        self.assertFalse(self.claim())
        self.assertFalse((self.store / "delivery.json").exists())

    def test_incident_recovery_and_completion(self):
        self.put("熔断 1 类")
        first, = self.claim()
        self.put("熔断 2 类")
        self.assertFalse(self.claim())
        self.put()
        self.assertFalse(self.claim())
        self.put("队列暂停")
        self.assertNotEqual(first["id"], self.claim()[0]["id"])
        self.put("处理结束", finished=True)
        self.assertEqual("finished", self.claim()[0]["kind"])

    def test_lease_and_ack(self):
        self.put(finished=True)
        first, = self.claim()
        self.assertFalse(self.claim())
        self.assertEqual(first["id"], self.claim(100+gate.LEASE)[0]["id"])
        gate.events("ack", [first["id"]], self.store)
        self.assertFalse(self.claim(100+3*gate.LEASE))
        self.put(finished=True, pid=2)
        self.assertTrue(self.claim())

    def test_bad_record_and_missing_heartbeat(self):
        self.path.write_text("{")
        self.assertEqual("invalid-record", self.claim()[0]["kind"])
        self.put()
        self.assertEqual("patrol-stale", self.claim(1001)[0]["kind"])
