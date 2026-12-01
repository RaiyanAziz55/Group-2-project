import unittest

from app import Demo, DemoError, authorize, risk_score


class PolicyTests(unittest.TestCase):
    def test_scope_and_approval(self):
        self.assertEqual(authorize("RED", "validate", "10.20.1.10")["needs_approval"], True)
        self.assertFalse(authorize("RED", "validate", "192.0.2.10")["allowed"])
        self.assertFalse(authorize("BLUE", "write_change", "10.20.1.10")["allowed"])
        self.assertFalse(authorize("RED", "validate", "not-an-ip")["allowed"])

    def test_risk_factors(self):
        self.assertEqual(risk_score(9, 8, 10), 9.2)
        with self.assertRaises(ValueError):
            risk_score(11, 8, 10)


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.demo = Demo()

    def test_approval_is_required_before_change(self):
        self.demo.run()
        with self.assertRaises(DemoError):
            self.demo.verify()
        self.assertEqual(self.demo.path["status"], "Open")
        self.demo.decide("approve")
        self.assertEqual(self.demo.path["status"], "Open")
        self.demo.verify()
        self.assertEqual(self.demo.path["status"], "Broken in sandbox")
        self.assertEqual(self.demo.plan["risk_after"], 5.2)
        self.assertTrue(self.demo.audit_valid())

    def test_rejection_and_stop_prevent_change(self):
        self.demo.run()
        self.demo.decide("reject")
        with self.assertRaises(DemoError):
            self.demo.verify()
        self.demo.reset()
        self.demo.stop()
        with self.assertRaises(DemoError):
            self.demo.run()
        self.assertTrue(self.demo.audit_valid())

    def test_tamper_is_detected(self):
        self.demo.run()
        self.demo.audit[1]["detail"] = "Modified after recording"
        self.assertFalse(self.demo.audit_valid())


if __name__ == "__main__":
    unittest.main()
