import unittest
import numpy as np
from tools import music_rhythm_probe as p

class TemporalTests(unittest.TestCase):
    def test_periodic_envelope(self):
        for lag in (40,50,75):
            a=np.zeros(2000); a[::lag]=1
            r=p.pulse(a)
            self.assertEqual(r["status"],"PERIODICITY_CANDIDATES")
            self.assertTrue(any(abs(x["lag_s"]-lag/p.HZ)<0.001 for x in r["candidates"]))

    def test_noise_not_periodic(self):
        a=np.random.default_rng(42).random(2000)
        self.assertEqual(p.pulse(a)["candidates"],[])

    def test_silence_constant_and_short_unknown(self):
        for a in (np.zeros(2000),np.ones(2000),np.ones(200)):
            self.assertEqual(p.pulse(a)["status"],"INSUFFICIENT_SUPPORT")

    def test_actual_synthetic_audio_pulse(self):
        t=np.arange(p.SR*12)/p.SR
        x=(np.sin(2*np.pi*440*t)*(t%0.5<0.07)).astype(np.float32)
        r=p.analyze(np.stack([x,x],axis=1))
        self.assertTrue(any(abs(q["lag_s"]-0.5)<0.02 for q in r["whole_track_periodicity"]["mid"]["candidates"]))
        self.assertEqual(len(r["independent_nonoverlap_windows"]),1)

    def test_stereo_antiphase_not_cancelled(self):
        t=np.arange(p.SR*2)/p.SR
        x=np.sin(2*np.pi*440*t)
        a=p.analyze(np.stack([x,x],axis=1))
        b=p.analyze(np.stack([x,-x],axis=1))
        self.assertEqual(a,b)
        self.assertTrue(all(d["relative_mean_square_db"] is not None for d in a["equal_duration_deciles"]))

    def test_energy_step(self):
        t=np.arange(p.SR*10)/p.SR
        x=np.sin(2*np.pi*440*t)*np.where(t<5,0.1,1.0)
        r=p.analyze(np.stack([x,x],axis=1))
        a,b=r["equal_duration_deciles"][1],r["equal_duration_deciles"][8]
        self.assertAlmostEqual(b["relative_mean_square_db"]-a["relative_mean_square_db"],20,places=1)
        self.assertTrue(r["energy_is_not_artistic_dramaturgy"])

    def test_silent_energy_unknown(self):
        r=p.analyze(np.zeros((p.SR*10,2)))
        self.assertTrue(all(d["relative_mean_square_db"] is None for d in r["equal_duration_deciles"]))
        self.assertIsNone(r["finite_decile_energy_span_db"])

    def test_hash_and_transport_guard(self):
        d={"body_status":"COMPLETE_READ","http_status":200,"sha256":"a"*64}
        self.assertTrue(p.hash_bound(d,"a"*64))
        self.assertFalse(p.hash_bound(d,"b"*64))
        self.assertFalse(p.hash_bound(dict(d,http_status=206),"a"*64))
        self.assertFalse(p.hash_bound(dict(d,body_status="READ_FAILED"),"a"*64))

    def test_invalid_channels(self):
        with self.assertRaises(ValueError):
            p.analyze(np.zeros((p.SR,1)))

if __name__=="__main__":
    unittest.main()
