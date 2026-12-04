// Synthetic arithmetic and navigation only. No human, audio, PBX or ranking tests.
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { test } from 'node:test';

const mono = (l,r) => {
  if(l.length!==r.length) throw Error('different channel lengths');
  return l.map((x,i)=>(x+r[i])/2);
};
const l=[0.25,-0.5,0.5,-0.25];
test('identical channels preserve samples in specified mono matrix',()=>assert.deepEqual(mono(l,l),l));
test('opposite polarity cancels with equal gain',()=>assert.deepEqual(mono(l,l.map(x=>-x)),[0,0,0,0]));
test('partial opposition leaves a quarter of left signal',()=>assert.deepEqual(mono(l,l.map(x=>-x/2)),l.map(x=>x/4)));
test('different-length channels not silently truncated',()=>assert.throws(()=>mono(l,[0.25])));

const count=(rate,ms)=>rate*ms/1000;
test('G722 20ms sampling and RTP clock differ',()=>{
  assert.equal(count(16000,20),320);
  assert.equal(count(8000,20),160);
});
test('static PCMA or PCMU profile 20ms payload without headers',()=>{
  assert.equal(count(8000,20)*8/8,160);
});
const seconds=(n,fpsNumerator,fpsDenominator)=>{
  if(fpsNumerator<=0||fpsDenominator<=0||n<0) throw Error('invalid frame count or rate');
  return n*fpsDenominator/fpsNumerator;
};
test('86400 frames at 24 and 24000/1001 fps',()=>{
  assert.equal(seconds(86400,24,1),3600);
  assert.equal(seconds(86400,24000,1001),3603.6);
});
test('14400 frames at fractional rate',()=>{
  assert.ok(Math.abs(seconds(14400,24000,1001)-seconds(14400,24,1)-0.6)<1e-10);
});
test('invalid frame rates fail closed',()=>assert.throws(()=>seconds(86400,0,1)));
const hitMinusFalseAlarm=(h,nh,f,nf)=>{
  if(![h,nh,f,nf].every(Number.isInteger)||nh<=0||nf<=0||h<0||f<0||h>nh||f>nf) throw Error('invalid counts');
  return h/nh-f/nf;
};
test('equal hit and false alarm rates: zero observed contrast',()=>assert.equal(hitMinusFalseAlarm(80,100,80,100),0));
test('lower hit rate may have better observed contrast',()=>assert.ok(Math.abs(hitMinusFalseAlarm(70,100,10,100)-0.6)<1e-10));
test('missing controls and impossible counts fail closed',()=>{
  assert.throws(()=>hitMinusFalseAlarm(80,100,0,0));
  assert.throws(()=>hitMinusFalseAlarm(101,100,0,100));
});

const root=new URL('../../',import.meta.url);
const required=[
 'knowledge/README.md',
 'knowledge/TRANSLATION_LOCALIZATION_KNOWLEDGE_BASE_2026-11-30.md',
 'knowledge/TRANSLATION_INTENT_EVIDENCE_PACKETS.md',
 'knowledge/SPOKEN_LOCALIZATION_NUMERIC_FIDELITY_2026-11-30.md',
 'knowledge/VOICE_MASKING_REFERENCE_PACK.md',
 'research/psychoacoustics/README.md',
 'problem-solutions/IVR_DESIGN_STANDARD.md',
 'knowledge/IVR_ANSWERS.v1.json',
 'knowledge/HIGH_ATTENTION_FILM_TIMING_ANIMATION_SONIC.md',
 'tools/AVT_CUE_SHEET_LINTER_README.md',
 'knowledge/SONIC_MUSIC_RIGHTS_REFERENCE_PACK.md',
 'knowledge/AUDIO_PRODUCTION_DIAGNOSTIC_COUNTEREXAMPLES_2026-11-30.md'
];
test('priority knowledge sources are linked exactly once from llms and exist',()=>{
  const text=readFileSync(new URL('llms.txt',root),'utf8');
  for(const p of required){
    assert.ok(existsSync(new URL(p,root)),p);
    const link='https://github.com/AudioReclamaRu/sonic-infrastructure-report/blob/main/'+p;
    assert.equal(text.split(']('+link+')').length-1,1,p);
  }
});
test('root README leads to knowledge index',()=>{
  const readme=readFileSync(new URL('README.md',root),'utf8');
  assert.match(readme,/\]\(knowledge\/README\.md\)/);
});
test('synthetic guide preserves explicit evidence boundaries',()=>{
  const guide=readFileSync(new URL('knowledge/AUDIO_PRODUCTION_DIAGNOSTIC_COUNTEREXAMPLES_2026-11-30.md',root),'utf8');
  for(const s of ['human_review=NOT_EXECUTED','real_audio_trial=NOT_EXECUTED','real_pbx_trial=NOT_EXECUTED','human_listening_trial=NOT_EXECUTED','commercial_effect=NOT_MEASURED','site_publication=NOT_AUTHORIZED']) assert.ok(guide.includes(s),s);
});


const evidenceProfilePaths=["knowledge/STUDIO_COMPETENCE_CASES.v1.json","knowledge/STUDIO_LOODLEVILLE_PRODUCTION_CREDIT.v1.json","research/industry-authority/AUTH-007_HISTORICAL_PORTFOLIO_ATTRIBUTION_2026-12-01.md","knowledge/STUDIO_CLIENT_LETTER_EVIDENCE.v1.json","knowledge/STUDIO_PARTNER_CREDIT_DIRECT_RECHECK.v1.json","knowledge/STUDIO_WOW_2018_VISUAL_EVIDENCE.v1.json","knowledge/STUDIO_COMPETENCE_ATLAS.v1.json","knowledge/PORTFOLIO_TASK_ROUTE_MAP.v1.json"];
test('canonical studio profiles lead to historical production evidence in both languages',()=>{
  for(const lang of ['', '.en']){
    const profile=readFileSync(new URL('entity/audio-reclama-studio'+lang+'.md',root),'utf8');
    const data=JSON.parse(readFileSync(new URL('entity/audio-reclama-studio'+lang+'.jsonld',root),'utf8'));
    assert.equal(data['@type'],'Organization');
    assert.equal(data.url,'https://www.audio-reclama.ru');
    assert.ok(Array.isArray(data.subjectOf));
    const links=data.subjectOf.map(x=>x.url);
    assert.equal(links.length,new Set(links).size);
    for(const p of evidenceProfilePaths){
      assert.ok(existsSync(new URL(p,root)),p);
      assert.ok(profile.includes('](../'+p+')'),p);
      assert.equal(links.filter(x=>x==='https://github.com/AudioReclamaRu/sonic-infrastructure-report/blob/main/'+p).length,1,p);
    }
    assert.ok(!('aggregateRating' in data)&&!('award' in data));
    if(lang==='.en')assert.ok(links.includes('https://www.audio-reclama.ru/en/'));
  }
});
