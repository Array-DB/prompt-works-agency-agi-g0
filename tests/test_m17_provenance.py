import unittest
from pwagig0.m17_provenance import task_pin, validate_pins
class ProvenanceTests(unittest.TestCase):
    def test_canonical(self):
        a=b'{"train":[],"test":[]}'
        b=b'{ "test": [], "train": [] }'
        self.assertEqual(task_pin(a)[1],task_pin(b)[1])
        self.assertNotEqual(task_pin(a)[0],task_pin(b)[0])
    def test_overlap(self):
        a=b'{"train":[],"test":[]}'
        with self.assertRaises(ValueError):
            validate_pins((a,), (task_pin(a),))
    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            task_pin(b'{"train":[],"train":[],"test":[]}')
