import unittest
from dataclasses import replace
from pwagig0.m17_decomposition import Evidence
from pwagig0.m17_native_evaluation import NativeRow, score_native

class ScoreIntegrityTests(unittest.TestCase):
    def test_substitution(self):
        records=[]
        Evidence.append(records,"start",{"arm":"direct","budget":10},True)
        Evidence.append(records,"predictions",{"predictions":(((1,),),),"work":3},True)
        row=NativeRow("direct",(((1,),),),3,tuple(records),records[-1].hash)
        self.assertTrue(score_native(row,row.predictions))
        for changed in (replace(row,arm="flat"),replace(row,work=4),replace(row,predictions=(((2,),),))):
            self.assertFalse(score_native(changed,changed.predictions))
