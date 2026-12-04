import unittest
import numpy as np
import caas_music_structure_probe as p
from caas_spatial_probe import spatial_views, view_features, synth_stems, mix, energy

class SpatialTests(unittest.TestCase):
    def setUp(self):
        t=np.arange(4*p.RATE)/p.RATE
        self.lead=.1*np.sin(2*np.pi*440*t)
        self.backing=.2*np.sin(2*np.pi*110*t)

    def test_exact_common_signal(self):
        x=np.column_stack((self.lead,self.lead))
        v,f,m=spatial_views(x)
        np.testing.assert_allclose(v["CENTER_DOMINANT_MASK"],self.lead,atol=1e-9)
        self.assertAlmostEqual(f["CENTER_DOMINANT_MASK"],1,places=8)
        self.assertEqual(f["SIDE_DIFFERENCE"],0)

    def test_hard_panned_signal_not_common(self):
        v,f,_=spatial_views(np.column_stack((self.lead,np.zeros_like(self.lead))))
        self.assertLess(f["CENTER_DOMINANT_MASK"],1e-8)
        self.assertAlmostEqual(f["SIDE_DIFFERENCE"],.5)
        self.assertAlmostEqual(f["MID_SUM"],.5)

    def test_identifiable_fixture_improves_lead_error(self):
        v,f,_=spatial_views(mix(self.lead,self.backing,"CENTER_LEAD_PANNED_BACKING"))
        e0=energy(v["MID_SUM"]-self.lead)
        e1=energy(v["CENTER_DOMINANT_MASK"]-self.lead)
        self.assertLess(e1,e0*.05)

    def test_colocated_mixture_is_not_separated(self):
        x=mix(self.lead,self.backing,"COLOCATED_CENTER")
        v,f,m=spatial_views(x)
        np.testing.assert_allclose(v["CENTER_DOMINANT_MASK"],self.lead+self.backing,atol=1e-9)
        self.assertFalse(m["source_identity_verified"])

    def test_panned_lead_can_be_removed(self):
        v,_,_=spatial_views(mix(self.lead,self.backing,"PANNED_LEAD_CENTER_BACKING"))
        self.assertLess(energy(v["CENTER_DOMINANT_MASK"]-self.backing),energy(self.lead)*.05)

    def test_antiphase_common_center_ineligible(self):
        v,f,m=spatial_views(np.column_stack((self.lead,-self.lead)))
        self.assertEqual(f["CENTER_DOMINANT_MASK"],0)
        self.assertAlmostEqual(f["SIDE_DIFFERENCE"],1)
        self.assertAlmostEqual(m["left_right_uncentered_correlation"],-1)

    def test_silence_not_evidence(self):
        data,m=view_features(np.zeros((4*p.RATE,2)))
        self.assertEqual(data,{})
        self.assertIsNone(m["spatial"]["mid_energy_fraction"])

    def test_channel_swap_does_not_change_common_view(self):
        x=mix(self.lead,self.backing,"CENTER_LEAD_PANNED_BACKING")
        a,af,_=spatial_views(x)
        b,bf,_=spatial_views(x[:,::-1])
        np.testing.assert_allclose(a["CENTER_DOMINANT_MASK"],b["CENTER_DOMINANT_MASK"],atol=1e-10)
        np.testing.assert_allclose(a["SIDE_DIFFERENCE"],-b["SIDE_DIFFERENCE"],atol=1e-10)
        self.assertEqual(af,bf)

    def test_mid_side_energy_accounting(self):
        _,f,_=spatial_views(mix(self.lead,self.backing,"CENTER_LEAD_PANNED_BACKING"))
        self.assertAlmostEqual(f["MID_SUM"]+f["SIDE_DIFFERENCE"],1,places=12)

    def test_invalid_signal(self):
        for x in (self.lead,np.full((4*p.RATE,2),np.nan)):
            with self.assertRaises(ValueError): spatial_views(x)

if __name__=="__main__":
    unittest.main()
