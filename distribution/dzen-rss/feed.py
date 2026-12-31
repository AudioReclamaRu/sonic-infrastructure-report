"""Independent offline KG publishing fixture. No network, sign-in or deployment."""
from dataclasses import dataclass
from datetime import datetime
from email.utils import format_datetime
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import hashlib,json,re,xml.etree.ElementTree as ET
DRAFT='DRAFT'; READY='READY'; NS='http://purl.org/rss/1.0/modules/content/'
ET.register_namespace('content',NS)
ALLOWED={'a':{'href'},'p':set(),'strong':set(),'em':set(),'b':set(),'i':set(),'h1':{'id'},'h2':{'id'},'h3':{'id'},'h4':{'id'},'ul':set(),'ol':set(),'li':set(),'figure':set(),'figcaption':{'aria-hidden'},'img':{'src','alt'},'blockquote':set(),'br':set()}
@dataclass(frozen=True)
class Article:
 slug:str; title:str; body:str; assets:tuple; publication_time:str|None; state:str=DRAFT

class Check(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.images=[];self.text=[]
 def handle_starttag(self,tag,attrs):
  if tag not in ALLOWED or any(k not in ALLOWED[tag] for k,v in attrs):raise ValueError('Unsupported markup: '+tag)
  d=dict(attrs)
  if tag=='a':
   href=d.get('href','');u=urlsplit(href)
   if u.scheme!='https' or not u.hostname or u.username or u.password:raise ValueError('Only absolute HTTPS links')
   self.links.append(href)
  if tag=='img':
   name=d.get('src','')
   if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,120}\.(?:png|jpg|jpeg)',name,re.I):raise ValueError('Image must be a local named asset')
   if not d.get('alt','').strip():raise ValueError('Image alt required')
   self.images.append(name)
 def handle_data(self,data):self.text.append(data)

def check_origin(origin,fixture):
 u=urlsplit(origin)
 if u.scheme!='https' or not u.hostname or u.username or u.password or u.path not in ('','/') or u.query or u.fragment:raise ValueError('Expected HTTPS origin')
 if not fixture or not u.hostname.endswith('.invalid'):raise ValueError('Offline-only until independently verified real origin and publication authority')
 return origin.rstrip('/')

def checked_article(article):
 if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',article.slug):raise ValueError('Invalid slug')
 if not 1<=len(article.title)<=200:raise ValueError('Invalid title')
 dt=datetime.fromisoformat(article.publication_time or '')
 if dt.utcoffset() is None:raise ValueError('Publication date must have timezone')
 ck=Check();ck.feed(article.body);ck.close()
 assets=dict(article.assets)
 if len(assets)!=len(article.assets) or set(ck.images)!=set(assets):raise ValueError('Image references and assets do not match exactly')
 for name,data in assets.items():
  if not isinstance(data,bytes) or not (data.startswith(b'\x89PNG\r\n\x1a\n') if name.lower().endswith('.png') else data.startswith(b'\xff\xd8\xff')):raise ValueError('Unsupported image bytes')
 return dt,ck,assets

def build_feed(articles,out,origin,fixture=False):
 origin=check_origin(origin,fixture); out=Path(out); slugs=set(); prepared=[]
 if out.exists() and (not out.is_dir() or any(out.iterdir())):raise ValueError('Use a fresh empty generation directory')
 for a in articles:
  if a.slug in slugs:raise ValueError('Duplicate stable article ID')
  slugs.add(a.slug)
  if a.state==DRAFT:continue
  if a.state!=READY:raise ValueError('Unknown release state')
  dt,ck,assets=checked_article(a); prepared.append((dt,a,ck,assets))
 prepared.sort(key=lambda row:(row[0],row[1].slug),reverse=True)
 rss=ET.Element('rss',version='2.0');channel=ET.SubElement(rss,'channel')
 for tag,value in [('title','Культура Голоса · ОФЛАЙН-ТЕСТ'),('link',origin+'/'),('description','TEST ONLY — not a real site or publication'),('language','ru')]:ET.SubElement(channel,tag).text=value
 for dt,a,ck,assets in prepared:
  page_url=origin+'/articles/'+a.slug+'/'
  item=ET.SubElement(channel,'item')
  for tag,value in [('title',a.title),('link',page_url),('pubDate',format_datetime(dt)),('description',' '.join(' '.join(ck.text).split())[:240])]:ET.SubElement(item,tag).text=value
  ET.SubElement(item,'guid',isPermaLink='false').text='urn:kg:'+a.slug
  body=a.body
  for name in ck.images:
   body=re.sub(r'(\bsrc\s*=\s*)([\"\'])'+re.escape(name)+r'\2',lambda m:m.group(1)+m.group(2)+page_url+name+m.group(2),body)
  ET.SubElement(item,'{'+NS+'}encoded').text=body
 xml=ET.tostring(rss,encoding='utf-8',xml_declaration=True)
 if len(xml)>10_000_000 or len(prepared)>500:raise ValueError('Conservative offline feed size limit')
 out.mkdir(parents=True,exist_ok=True)
 for dt,a,ck,assets in prepared:
  folder=out/'articles'/a.slug;folder.mkdir(parents=True,exist_ok=True)
  for name,data in assets.items():(folder/name).write_bytes(data)
  (folder/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+escape(a.title)+'</title><meta name="robots" content="noindex,nofollow"><style>body{max-width:760px;margin:auto;padding:1rem;font:18px/1.55 system-ui}img{max-width:100%;height:auto}figure{margin:1rem 0}a{overflow-wrap:anywhere}</style><body><p><strong>ОФЛАЙН-ТЕСТ. НЕ ОПУБЛИКОВАНО.</strong></p>'+a.body+'</body></html>',encoding='utf-8')
 (out/'rss.xml').write_bytes(xml)
 return {'item_count':len(prepared),'bytes':len(xml),'article_links':sum(len(x[2].links) for x in prepared),'article_images':sum(len(x[2].images) for x in prepared),'live':False}

def export(source,out,origin,fixture=False,release_state=DRAFT):
 check_origin(origin,fixture); source=Path(source)
 lock=json.loads((source/'RELEASE-LOCK-R17.json').read_text())
 for name,digest in lock['content_hashes'].items():
  if Path(name).name!=name or hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:raise ValueError('Release lock mismatch: '+name)
 html=(source/'Dzen-LORD-2027-R17-editor.html').read_text()
 m=re.search(r'<body(?:\s[^>]*)?>(.*?)</body>',html,re.S|re.I)
 if not m:raise ValueError('Body missing')
 assets=tuple((name,(source/name).read_bytes()) for name in lock['content_hashes'] if re.search(r'\.(?:png|jpg|jpeg)$',name,re.I))
 a=Article('lord-2027',lock['title'],m.group(1),assets,'2026-12-31T12:00:00+03:00',release_state)
 return build_feed([a],out,origin,fixture=True)

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(export(a.source,a.output,'https://kg.example.invalid',fixture=True,release_state=READY),ensure_ascii=False))
