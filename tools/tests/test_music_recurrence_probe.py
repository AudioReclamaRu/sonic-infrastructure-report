import unittest
import numpy as np
from tools import music_recurrence_probe as r
from tools import music_rhythm_probe as p

def sequence(seed):
    g=np.random.default_rng(seed)
    power=10**(g.normal(0,3,16)/10)
    shape=10*np.log10(g.dirichlet([1,1,1],16))
    return power,shape

class RecurrenceTests(unittest.TestCase):
    def test_exact_dynamic_repetition(self):
        e,s=sequence(19)
        z=r.analyze_bins(np.tile(e,2),np.tile(s,(2,1)))
        self.assertEqual(z["tested_nonoverlap_pairs"],1)
        self.assertEqual(z["candidate_count"],1)

    def test_circular_shift_is_not_fixed_alignment(self):
        e,s=sequence(19)
        z=r.analyze_bins(np.r_[e,np.roll(e,3)],np.vstack([s,np.roll(s,3,axis=0)]))
        self.assertEqual(z["candidate_count"],0)
        self.assertEqual(z["tested_nonoverlap_pairs"],1)

    def test_energy_only_does_not_pass(self):
        e,s=sequence(19); _,other=sequence(81)
        z=r.analyze_bins(np.tile(e,2),np.vstack([s,other]))
        self.assertEqual(z["candidate_count"],0)

    def test_spectral_shape_only_does_not_pass(self):
        e,s=sequence(19); other,_=sequence(81)
        z=r.analyze_bins(np.r_[e,other],np.tile(s,(2,1)))
        self.assertEqual(z["candidate_count"],0)

    def test_stationary_backing_is_ineligible(self):
        e,s=sequence(19)
        z=r.analyze_bins(np.tile(e,2),np.tile(s[0],(32,1)))
        self.assertEqual(z["insufficient_variation_windows"],2)
        self.assertEqual(z["status"],"INSUFFICIENT_ELIGIBLE_WINDOWS")

    def test_low_energy_edges_not_active_dynamics(self):
        a,db,z=r.active_profile(np.array([1e-8,1e-8,1.,1.,.1,1.,1e-8]))
        self.assertEqual(z["leading_low_energy_s"],1.)
        self.assertEqual(z["trailing_low_energy_s"],.5)
        self.assertEqual(z["active_bins"],4)
        self.assertEqual(z["interior_low_energy_bins"],0)
        self.assertTrue(np.isnan(db[0]))

    def test_no_positive_reference_is_unknown(self):
        _,_,z=r.active_profile(np.zeros(32))
        self.assertEqual(z["status"],"NO_POSITIVE_REFERENCE")
        self.assertIsNone(z["active_bins"])

    def test_short_record_not_a_negative_result(self):
        e,s=sequence(19)
        z=r.analyze_bins(e,s)
        self.assertEqual(z["tested_nonoverlap_pairs"],0)
        self.assertEqual(z["status"],"INSUFFICIENT_ELIGIBLE_WINDOWS")

    def test_stereo_antiphase_is_not_silence(self):
        t=np.arange(p.SR*2)/p.SR
        x=np.sin(2*np.pi*440*t)
        a,b=r.bin_features(np.stack([x,x],axis=1))
        c,d=r.bin_features(np.stack([x,-x],axis=1))
        np.testing.assert_allclose(a,c)
        np.testing.assert_allclose(b,d)
        self.assertTrue((a>0).all())

    def test_repeated_synthetic_audio_fixed_windows(self):
        g=np.random.default_rng(42)
        t=np.arange(p.SR//2)/p.SR
        tones=np.stack([np.sin(2*np.pi*f*t) for f in (110,600,3000)])
        chunks=[]
        for _ in range(16):
            w=g.uniform(.1,1,3)
            chunks.append((w@tones)*g.uniform(.2,1))
        x=np.concatenate(chunks+chunks+chunks[:2])
        z=r.analyze(np.stack([x,x],axis=1))
        self.assertEqual(z["tested_nonoverlap_pairs"],1)
        self.assertEqual(z["candidate_count"],1)

if __name__=="__main__":
    unittest.main()
