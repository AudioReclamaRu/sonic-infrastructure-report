import tempfile, unittest, xml.etree.ElementTree as ET
from pathlib import Path
from feed import export, DRAFT, READY
P=Path(__file__).resolve().parent/'source'/'lord-2027'
NS={'content':'http://purl.org/rss/1.0/modules/content/'}
class FeedTests(unittest.TestCase):
 def test_fixture_keeps_article_links_images_and_stable_guid(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td); r=export(P,out,'https://kg.example.invalid',fixture=True,release_state=READY)
   self.assertEqual(r['article_links'],134); self.assertEqual(r['article_images'],4)
   tree=ET.parse(out/'rss.xml'); it=tree.find('./channel/item')
   self.assertEqual(it.find('guid').text,'urn:kg:lord-2027'); self.assertFalse(it.find('guid').attrib.get('isPermaLink')=='true')
   self.assertIn('https://kg.example.invalid/articles/lord-2027/cover.jpg',it.find('content:encoded',NS).text)
   self.assertTrue((out/'articles/lord-2027/index.html').is_file())
   self.assertEqual(len(tree.findall('./channel/item')),1)
 def test_live_requires_real_origin_and_actual_release(self):
  with tempfile.TemporaryDirectory() as td:
   for origin in ('https://kg.example.invalid','https://kg.example.com'):
    with self.assertRaises(ValueError): export(P,Path(td),origin,fixture=False,release_state=DRAFT)
 def test_export_explicit_draft_does_not_leak(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td); r=export(P,root,'https://kg.example.invalid',fixture=True,release_state=DRAFT)
   self.assertEqual(r['item_count'],0)
   self.assertFalse((root/'articles/lord-2027').exists())
 def test_bad_lock_does_not_export(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaises((FileNotFoundError,ValueError)): export(Path(td),Path(td)/'out','https://kg.example.invalid',fixture=True)

class GenericFeedTests(unittest.TestCase):
 def test_two_independent_materials_and_duplicate_rejection(self):
  from feed import build_feed, Article
  a=Article('demo-one','Title one','<p>One</p>',(), '2026-12-31T12:00:00+03:00','READY')
  b=Article('demo-two','Title two','<p>Two</p>',(), '2026-12-31T12:05:00+03:00','READY')
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); result=build_feed([a,b],root,'https://kg.example.invalid',fixture=True)
   self.assertEqual(result['item_count'],2)
   self.assertEqual([x.find('guid').text for x in ET.parse(root/'rss.xml').findall('./channel/item')],['urn:kg:demo-two','urn:kg:demo-one'])
   with self.assertRaises(ValueError):build_feed([a,a],root/'dup','https://kg.example.invalid',fixture=True)
 def test_draft_never_enters_feed(self):
  from feed import build_feed, Article
  draft=Article('draft','Private','<p>unreleased</p>',(),None,'DRAFT')
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); r=build_feed([draft],root,'https://kg.example.invalid',fixture=True)
   self.assertEqual(r['item_count'],0);self.assertFalse((root/'articles/draft').exists())
 def test_missing_asset_fails_closed(self):
  from feed import build_feed, Article
  a=Article('missing','Title','<p>Text</p><img src="missing.png" alt="test">',(), '2026-12-31T12:00:00+03:00','READY')
  with tempfile.TemporaryDirectory() as tmp:
   with self.assertRaises(ValueError):build_feed([a],Path(tmp),'https://kg.example.invalid',fixture=True)
 def test_insecure_markup_fails_closed(self):
  from feed import build_feed, Article
  a=Article('bad','Title','<p>Text</p><script>bad()</script>',(), '2026-12-31T12:00:00+03:00','READY')
  with tempfile.TemporaryDirectory() as tmp:
   with self.assertRaises(ValueError):build_feed([a],Path(tmp),'https://kg.example.invalid',fixture=True)
 def test_refuses_nonempty_output_to_prevent_stale_pages(self):
  from feed import build_feed, Article
  a=Article('ready','Title','<p>Ready</p>',(), '2026-12-31T12:00:00+03:00','READY')
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); (root/'stale').write_text('old')
   with self.assertRaises(ValueError):build_feed([a],root,'https://kg.example.invalid',fixture=True)
   self.assertEqual((root/'stale').read_text(),'old')

if __name__=='__main__':unittest.main()
