import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pwagig0.m17_benchmark_entry import load_pinned
from pwagig0.m17_provenance import solver_pin, task_pin

class ProvenanceIntegrationTests(unittest.TestCase):
    def test_load_and_tamper(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            (root/"src").mkdir()
            (root/"src"/"solver.py").write_text("pass")
            historical=root/"research/data/arc-agi-m16"
            historical.mkdir(parents=True)
            old=b'{"entries":[]}'
            (historical/"manifest.json").write_bytes(old)
            dataset=root/"fixture"
            dataset.mkdir()
            entries=[]
            for i in range(60):
                grid=[[i//10,i%10]]
                raw=json.dumps({"train":[{"input":grid,"output":grid}],"test":[{"input":grid,"output":grid}]}).encode()
                ident=f"{i:08x}"
                (dataset/(ident+".json")).write_bytes(raw)
                entries.append({"id":ident,"split":"exploratory" if i<24 else "locked","pins":task_pin(raw)})
            manifest=json.dumps({"entries":entries}).encode()
            (dataset/"manifest.json").write_bytes(manifest)
            args=(root,dataset,solver_pin(root)[0],sha256(manifest).hexdigest())
            with patch("pwagig0.m17_benchmark_entry.PINS",()), patch("pwagig0.m17_benchmark_entry.M16_MANIFEST_SHA256",sha256(old).hexdigest()):
                dev,locked=load_pinned(*args)
                self.assertEqual((len(dev),len(locked)),(24,36))
                path=dataset/"00000000.json"
                path.write_bytes(path.read_bytes()+b" ")
                with self.assertRaises(ValueError):
                    load_pinned(*args)
