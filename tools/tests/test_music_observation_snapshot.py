import copy
import unittest
from tools.music_observation_snapshot import validate, read, SNAPSHOT, INVENTORY
try:
    import numpy as np
    from tools.caas_waveform_compare import RATE, search
except ImportError:
    np=None

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.d,self.i=read(SNAPSHOT),read(INVENTORY)

    def test_exact_frozen_observations(self):
        self.assertEqual(len(validate(self.d,self.i)),16)

    def test_changed_source_rejected(self):
        self.d["source"]["job_id"]=0
        with self.assertRaisesRegex(ValueError,"provenance"):
            validate(self.d,self.i)

    def test_master_clipping_not_inferred(self):
        self.d["policy"]["master_clipping_verified"]=True
        with self.assertRaisesRegex(ValueError,"promoted"):
            validate(self.d,self.i)

    def test_motif_identity_not_inferred(self):
        self.d["derived"]["caas"]["musical_relation"]="SAME_MELODY"
        with self.assertRaisesRegex(ValueError,"musical relation"):
            validate(self.d,self.i)

    def test_fake_duration_rejected(self):
        self.d["rows"][0]["signal"]["decoded_seconds"]+=1
        with self.assertRaisesRegex(ValueError,"metric drift"):
            validate(self.d,self.i)

@unittest.skipUnless(np is not None,"numpy required for comparison")
class WaveformTests(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(42)
        self.a=rng.normal(0,0.12,6*RATE)
        self.other=rng.normal(0,0.12,8*RATE)

    def test_shift_gain_and_partial_copy(self):
        b=self.other.copy()
        lag=1234
        b[lag:lag+len(self.a)]=0.5*self.a
        result=search(self.a,b)
        c=result["longest_candidate"]
        self.assertEqual(result["status"],"ALIGNED_WAVEFORM_CANDIDATE")
        self.assertAlmostEqual(c["other_start_seconds"]-c["reference_start_seconds"],lag/RATE,places=4)
        self.assertGreaterEqual(c["reference_span_seconds"],5)

    def test_inverted_polarity(self):
        result=search(self.a,-0.7*self.a)
        self.assertEqual(result["longest_candidate"]["polarity"],"INVERTED")

    def test_independent_signal(self):
        self.assertIsNone(search(self.a,self.other)["longest_candidate"])

    def test_silence_not_shared_motif(self):
        result=search(np.zeros(4*RATE),np.zeros(4*RATE))
        self.assertEqual(result["status"],"NO_ELIGIBLE_WINDOWS")
        self.assertIsNone(result["max_abs_correlation"])

    def test_short_copy_not_contiguous_candidate(self):
        b=self.other.copy()
        b[:2*RATE]=self.a[:2*RATE]
        result=search(self.a,b)
        self.assertGreaterEqual(result["max_abs_correlation"],0.99)
        self.assertIsNone(result["longest_candidate"])

    def test_too_short(self):
        self.assertEqual(search(self.a[:RATE],self.other)["status"],"TOO_SHORT")

class FrozenComparisonTests(unittest.TestCase):
    def setUp(self):
        from tools import music_portfolio_context as m
        self.m=m
        self.snapshot=read(SNAPSHOT)
        self.comparison=read(m.COMPARISON)
        self.inventory=read(INVENTORY)

    def test_all_six_pairs(self):
        rows,cmp=self.m.validate(self.snapshot,self.comparison,self.inventory)
        self.assertEqual(len(rows),16)
        self.assertEqual(cmp["derived"]["reference_windows_tested"],183)

    def test_hash_drift_rejected(self):
        self.comparison["report"]["inputs"][0]["observed_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"hash binding"):
            self.m.validate(self.snapshot,self.comparison,self.inventory)

    def test_nonmatch_not_proof_of_distinct_melody(self):
        self.comparison["derived"]["same_melody"]=False
        with self.assertRaisesRegex(ValueError,"musical relation"):
            self.m.validate(self.snapshot,self.comparison,self.inventory)

if __name__=="__main__":
    unittest.main()
