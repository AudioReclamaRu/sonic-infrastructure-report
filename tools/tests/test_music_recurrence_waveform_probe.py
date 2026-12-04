import unittest
import numpy as np
from tools import music_recurrence_waveform_probe as w

def signal(seed=11):
    g=np.random.default_rng(seed)
    return g.normal(0,.1,(w.RATE*24,2))

class WaveformRecurrenceTests(unittest.TestCase):
    def test_exact_gain_shift(self):
        x=signal(); a=2*w.RATE; b=13*w.RATE; lag=137
        x[b+lag:b+lag+4*w.CHUNK]=.7*x[a:a+4*w.CHUNK]
        r=w.compare(x,2,13)
        self.assertEqual(r["fit"]["lag_samples"],lag)
        self.assertTrue(r["candidate"])
        self.assertEqual(len(r["holdouts"]),3)

    def test_fit_does_not_leak_into_holdout(self):
        x=signal(); a=2*w.RATE; b=13*w.RATE
        x[b:b+w.CHUNK]=x[a:a+w.CHUNK]
        r=w.compare(x,2,13)
        self.assertEqual(r["fit"]["left_right_corr"],[1.,1.])
        self.assertFalse(r["candidate"])

    def test_independent_noise_is_not_recurrence(self):
        self.assertFalse(w.compare(signal(),2,13)["candidate"])

    def test_one_channel_repeat_is_insufficient(self):
        x=signal(); a=2*w.RATE; b=13*w.RATE
        x[b:b+4*w.CHUNK,0]=x[a:a+4*w.CHUNK,0]
        self.assertFalse(w.compare(x,2,13)["candidate"])

    def test_periodic_tone_control(self):
        t=np.arange(w.RATE*24)/w.RATE
        x=np.stack([.1*np.sin(2*np.pi*100*t),.1*np.cos(2*np.pi*100*t)],axis=1)
        self.assertFalse(w.compare(x,2,13)["candidate"])

    def test_silence_unknown(self):
        r=w.compare(np.zeros((w.RATE*24,2)),2,13)
        self.assertIsNone(r["candidate"])
        self.assertEqual(r["status"],"INSUFFICIENT_FIT_SUPPORT")

    def test_dominant_backing_cannot_identify_foreground(self):
        x=signal(); a=2*w.RATE; b=13*w.RATE
        shared=x[a:a+4*w.CHUNK].copy()
        g=np.random.default_rng(42)
        x[a:a+4*w.CHUNK]=shared+g.normal(0,.005,shared.shape)
        x[b:b+4*w.CHUNK]=shared+g.normal(0,.005,shared.shape)
        self.assertTrue(w.compare(x,2,13)["candidate"])
        self.assertEqual(w.PARAMETERS["post_selection_exploratory"],True)

if __name__=="__main__":
    unittest.main()
