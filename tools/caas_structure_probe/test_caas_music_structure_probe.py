import hashlib
import subprocess
import shutil
import unittest
import numpy as np
from caas_music_structure_probe import (bind, compare, extract, best_match, synthetic_tones,
    tempo_candidates, RATE, CHROMA_SECONDS, WINDOW, TARGETS, decode)

class TestMusicStructure(unittest.TestCase):
    def test_hash_binding(self):
        raw=b"test"
        self.assertTrue(bind(raw,hashlib.sha256(raw).hexdigest()))
        self.assertFalse(bind(raw,b"changed"))
        self.assertFalse(bind(b"",hashlib.sha256(b"").hexdigest()))
        self.assertEqual(len({t[2] for t in TARGETS}),4)

    def test_regular_pulse_candidate(self):
        flux=np.zeros(1200)
        flux[::50]=1
        results=tempo_candidates(flux,100)
        self.assertTrue(any(abs(x['bpm_candidate']-120)<0.01 for x in results))
        self.assertEqual(tempo_candidates(np.zeros(1200),100),[])

    def test_pitch_class_transposition(self):
        notes=[60,64,67,62,69,65,71,63,68,61,66,70]*2
        a,_=extract(synthetic_tones(notes))
        b,_=extract(synthetic_tones([x+3 for x in notes]))
        result=compare(a,b)
        self.assertEqual(result['status'],'ORDERED_CHROMA_SIMILARITY_CANDIDATE')
        self.assertEqual(result['best']['pitch_class_rotation_other_to_reference'],9)
        self.assertGreater(result['best']['score'],0.94)
        self.assertFalse(result['melody_identity_established'])

    def test_same_histogram_different_order(self):
        a=np.eye(12)[list(range(12))*2]
        b=a[np.random.default_rng(42).permutation(len(a))]
        self.assertTrue(np.allclose(a.sum(0),b.sum(0)))
        self.assertEqual(compare(a,b)['status'],'NO_CANDIDATE_UNDER_FIXED_SCREEN')

    def test_reordered_actual_synthetic_audio(self):
        notes=[60,64,67,62,69,65,71,63,68,61,66,70]*2
        a,_=extract(synthetic_tones(notes))
        b,_=extract(synthetic_tones(np.random.default_rng(42).permutation(notes)))
        self.assertEqual(compare(a,b)['status'],'NO_CANDIDATE_UNDER_FIXED_SCREEN')

    def test_static_pitch_class_not_evidence(self):
        a=np.tile(np.eye(12)[0],(24,1))
        self.assertIsNone(best_match(a,a))

    def test_silence_unknown(self):
        c,s=extract(np.zeros(5*RATE))
        self.assertEqual(s['tempo_candidates'],[])
        self.assertIsNone(s['global_pitch_class_entropy_normalized'])
        self.assertEqual(compare(c,c)['status'],'NO_ELIGIBLE_CHROMA_WINDOW')

    def test_short_input_not_padded_into_match(self):
        a=np.eye(12)[:WINDOW-1]
        self.assertIsNone(best_match(a,a))

    def test_shift_control(self):
        a=np.eye(12)[[0,4,7,2,9,5,11,3,8,1,6,10]*2]
        b=np.concatenate([np.eye(12)[[2,2,2,2]],np.roll(a,5,axis=1)])
        best=best_match(a,b)
        self.assertGreater(best['score'],0.999)
        self.assertEqual(best['pitch_class_rotation_other_to_reference'],7)

    def test_end_to_end_pulse(self):
        t=np.arange(12*RATE)/RATE
        envelope=np.exp(-((t % 0.5)/0.025)**2)
        x=0.4*envelope*np.sin(2*np.pi*440*t)
        _,s=extract(x)
        self.assertTrue(any(abs(x['bpm_candidate']-120)<2 for x in s['tempo_candidates']))

    @unittest.skipUnless(shutil.which('ffmpeg'),'ffmpeg unavailable')
    def test_synthetic_stereo_mp3_through_actual_decode(self):
        raw=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:sample_rate=44100:duration=5','-ac','2','-c:a','libmp3lame','-b:a','192k','-f','mp3','pipe:1'],stdout=subprocess.PIPE,check=True,timeout=15).stdout
        x=decode(raw,5)
        self.assertLess(abs(len(x)/RATE-5),0.2)
        _,s=extract(x)
        self.assertGreater(s['nonzero_pitch_class_bins'],10)
        self.assertFalse(s['key_verified'])

    def test_gain_does_not_change_pitch_order_candidate(self):
        a=np.eye(12)[list(range(12))*2]
        b=np.roll(a,3,axis=1)*0.25
        self.assertGreater(best_match(a,b)['score'],0.999)

    def test_invalid_signal(self):
        with self.assertRaises(ValueError):
            extract(np.full(RATE,np.nan))
        with self.assertRaises(ValueError):
            best_match(np.full((24,12),np.nan),np.eye(12))

    def test_bidirectional_max_invariant(self):
        a=np.eye(12)[[0,4,7,2,9,5,11,3,8,1,6,10]*2]
        b=np.concatenate([np.eye(12)[[2,2,2]],np.roll(a,5,axis=1)])
        ab,ba=best_match(a,b),best_match(b,a)
        self.assertAlmostEqual(ab['score'],ba['score'],places=9)
        self.assertEqual((ab['pitch_class_rotation_other_to_reference']+ba['pitch_class_rotation_other_to_reference'])%12,0)

    def test_coarse_tempo_rescale(self):
        from benchmark_structure import melody,render
        notes=melody(1701)
        a,_=extract(render(notes))
        b,_=extract(render(notes,seconds=.2))
        self.assertEqual(compare(a,b)['status'],'ORDERED_CHROMA_SIMILARITY_CANDIDATE')

    def test_shared_backing_candidate_not_melody_identity(self):
        from benchmark_structure import melody,render
        notes,other=melody(1701),melody(1701+7777)
        self.assertFalse(np.array_equal(notes,other))
        a,_=extract(render(notes,backing=.85))
        b,_=extract(render(other,backing=.85))
        result=compare(a,b)
        self.assertEqual(result['status'],'ORDERED_CHROMA_SIMILARITY_CANDIDATE')
        self.assertFalse(result['melody_identity_established'])

    def test_missing_originals_do_not_produce_candidates(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from types import SimpleNamespace
        from caas_music_structure_probe import observe
        with TemporaryDirectory() as d:
            out=observe(SimpleNamespace(fetch=False,local_dir=Path(d)))
        self.assertEqual(out['status'],'INPUTS_INCOMPLETE')
        self.assertEqual(out['hash_bound_input_count'],0)
        self.assertEqual(len(out['pairs']),6)
        self.assertTrue(all(x['status']=='INPUT_NOT_BOUND' for x in out['pairs']))

if __name__=='__main__':
    unittest.main()
