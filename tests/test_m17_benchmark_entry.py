import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from pwagig0.m17_benchmark_entry import load_pinned
class EntryTests(unittest.TestCase):
    def test_bad_freeze(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            (root/"src").mkdir()
            (root/"src"/"solver.py").write_text("pass")
            with self.assertRaises(ValueError):
                load_pinned(root,root,"0"*64,"0"*64")
