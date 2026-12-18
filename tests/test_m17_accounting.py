import unittest
from pwagig0.m17_accounting import account
class AccountingTests(unittest.TestCase):
    def test_cost(self):
        details={"acquisition_work":10,"family_induction_work":2,"family_calibration_work":3,"m15_calibration_costs":[{"transfer_work":4,"arbitration_direct_work":5,"arbitration_compose_work":6}]}
        result=account(details,{"cold":7,"warm":8},{"warm"})
        self.assertEqual(result["cold"]["net_work"],7)
        self.assertEqual(result["warm"]["net_work"],38)
    def test_negative(self):
        with self.assertRaises(ValueError):
            account({},{"cold":-1},set())
