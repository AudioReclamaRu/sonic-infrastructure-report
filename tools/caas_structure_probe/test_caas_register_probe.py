import json
import unittest
import numpy as np
import caas_music_structure_probe as p
import caas_register_probe as q

N=12
FIXED={"a_start":0,"b_start":0,"b_time_ratio":1,"b_pitch_shift":0,"bins":N}
def fixture(low,mid):
    x=np.zeros((N,q.MAX_PITCH-q.MIN_PITCH+1))
    for i,(l,m) in enumerate(zip(low,mid)):
        for note,weight in ((l,1.),(m,1.)):
            if note is not None: x[i,note-q.MIN_PITCH]+=weight
    return x

class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.low=[40,43,47,45,41,46,42,44,48,49,50,51]
        self.mid=[60,64,67,62,69,65,71,63,68,61,66,70]

    def rows(self,a,b,params=FIXED):
        return {r["band"]:r for r in q.compare(a,b,params)}

    def test_candidate_exact_binding(self):
        d=json.loads(q.LEDGER.read_text())
        self.assertEqual(q.bind_candidate(d)["best"]["score"],.912307)
        d["report"]["pairs"][2]["best"]["score"]=.95
        with self.assertRaises(ValueError): q.bind_candidate(d)

    def test_same_register_and_pitch_shift(self):
        a=fixture(self.low,self.mid)
        b=q.shifted(a,1)
        r=self.rows(a,b,dict(FIXED,b_pitch_shift=-1))
        self.assertEqual(r["LOW_REGISTER"]["mean_centered_cosine"],1)
        self.assertEqual(r["MID_REGISTER"]["mean_centered_cosine"],1)
        self.assertGreater(r["MID_REGISTER"]["score_minus_cyclic_q95"],.9)

    def test_octave_fold_not_absolute_identity(self):
        a=fixture(self.low,self.mid)
        b=fixture(self.low,[n+12 for n in self.mid])
        r=self.rows(a,b)
        self.assertEqual(r["LOW_REGISTER"]["mean_centered_cosine"],1)
        self.assertLess(r["MID_REGISTER"]["mean_centered_cosine"],.1)

    def test_same_low_different_mid(self):
        a=fixture(self.low,self.mid)
        b=fixture(self.low,self.mid[1:]+self.mid[:1])
        r=self.rows(a,b)
        self.assertEqual(r["LOW_REGISTER"]["mean_centered_cosine"],1)
        self.assertLess(r["MID_REGISTER"]["mean_centered_cosine"],.1)

    def test_same_mid_different_low(self):
        a=fixture(self.low,self.mid)
        b=fixture(self.low[1:]+self.low[:1],self.mid)
        r=self.rows(a,b)
        self.assertLess(r["LOW_REGISTER"]["mean_centered_cosine"],.1)
        self.assertEqual(r["MID_REGISTER"]["mean_centered_cosine"],1)

    def test_low_support_abstains(self):
        a=fixture(self.low,[None]*N)
        r=self.rows(a,a)
        self.assertIsNone(r["MID_REGISTER"]["mean_centered_cosine"])
        self.assertEqual(r["MID_REGISTER"]["eligible_bins"],0)
        self.assertEqual(r["MID_REGISTER"]["status"],"INSUFFICIENT_REGISTER_SUPPORT")

    def test_fixed_alignment_does_not_search(self):
        a=fixture(self.low,self.mid)
        b=np.concatenate((np.zeros((2,a.shape[1])),a))
        self.assertEqual(self.rows(a,b,dict(FIXED,b_start=.5))["MID_REGISTER"]["mean_centered_cosine"],1)
        self.assertLess(self.rows(a,b)["MID_REGISTER"]["mean_centered_cosine"],.1)

    def test_pitch_shift_does_not_wrap(self):
        a=np.zeros((1,q.MAX_PITCH-q.MIN_PITCH+1));a[0,0]=1
        self.assertEqual(q.shifted(a,-1).sum(),0)

    def test_invalid_input_and_short_windows(self):
        a=fixture(self.low,self.mid)
        for b in (a[:5],a*np.nan,a*-1):
            with self.assertRaises(ValueError): q.compare(a,b,FIXED)

    def test_synthetic_audio_register_extraction(self):
        x=p.synthetic_tones(self.mid*2)
        a=q.extract_registers(x)
        row=self.rows(a,a)["MID_REGISTER"]
        self.assertEqual(row["mean_centered_cosine"],1)
        self.assertGreater(row["mean_band_energy_fraction_a"],.9)
        self.assertIsNone(self.rows(a,a)["LOW_REGISTER"]["mean_centered_cosine"])

    def test_silence_no_support(self):
        a=q.extract_registers(np.zeros(4*p.RATE))
        self.assertTrue(all(x["mean_centered_cosine"] is None for x in self.rows(a,a).values()))

if __name__=="__main__":
    unittest.main()
