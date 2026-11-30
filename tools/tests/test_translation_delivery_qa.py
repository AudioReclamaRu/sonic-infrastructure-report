import copy,json,tempfile,unittest
from pathlib import Path
from tools.check_translation_delivery_qa import ROOT,LEDGER,GUIDE,BRIDGE,OCT,OLD,PARENT,QUEUE,DOMAINS,validate,token_match
class TranslationDelivery(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
        p=json.loads((ROOT/LEDGER).read_text(encoding="utf-8"))
        for path in [LEDGER,GUIDE,BRIDGE,OCT,OLD,PARENT,QUEUE,DOMAINS,*p["methods"]]:
            dst=self.root/path; dst.parent.mkdir(parents=True,exist_ok=True); dst.write_bytes((ROOT/path).read_bytes())
    def mutate(self,fn,path=LEDGER):
        p=self.root/path; obj=json.loads(p.read_text(encoding="utf-8")); fn(obj); p.write_text(json.dumps(obj,ensure_ascii=False),encoding="utf-8"); self.assertTrue(validate(self.root))
    def test_valid(self): self.assertEqual(validate(self.root),[])
    def test_duplicate(self): self.mutate(lambda o:o["answers"].append(copy.deepcopy(o["answers"][0])))
    def test_missing_source(self): self.mutate(lambda o:o["answers"][0].update(source_ids=["FAKE"]))
    def test_fake_author(self): self.mutate(lambda o:o["readings"][2].update(attribution="SIGNED_BODY_BYLINE"))
    def test_wrong_blob(self): self.mutate(lambda o:o["readings"][0].update(blob_sha="bad"))
    def test_false_live(self): self.mutate(lambda o:o["readings"][0].update(live_equivalence="PASS"))
    def test_fiction(self): self.mutate(lambda o:o["answers"][0].update(reading_ids=["TR-READ-05"]))
    def test_release(self): self.mutate(lambda o:o.update(release="PUBLISHED"))
    def test_experiment(self): self.mutate(lambda o:o["tests_performed"].update(real_project="PASS"))
    def test_demand(self): self.mutate(lambda o:o["answers"][0].update(demand="MEASURED"))
    def test_parent(self): self.mutate(lambda o:o["answers"][0].update(parent_answer="FAKE"))
    def test_october(self): self.mutate(lambda o:o["articles"].pop(),OCT)
    def test_missing_method(self): self.mutate(lambda o:o["methods"].append("../missing"))
    def test_token_reorder(self): self.assertTrue(token_match("{order_id} {count}","{count} {order_id}"))
    def test_token_lost(self): self.assertFalse(token_match("{order_id} {count}","{order_id}"))
    def test_token_added(self): self.assertFalse(token_match("{order_id}","{order_id} {extra}"))
    def test_token_duplicate(self): self.assertFalse(token_match("{order_id}","{order_id} {order_id}"))
