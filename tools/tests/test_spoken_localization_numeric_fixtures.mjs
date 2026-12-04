// Synthetic examples only; not a general locale parser or linguistic acceptance test.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
const data = JSON.parse(readFileSync(new URL('../../knowledge/SPOKEN_LOCALIZATION_NUMERIC_FIXTURES.v1.json', import.meta.url), 'utf8'));
function evaluate(f) {
  const x = f.input;
  switch (f.type) {
    case 'decimal':
      if (f.locale === 'en-US' && /^\d{1,3}(,\d{3})+$/.test(x)) return x.replaceAll(',', '');
      if (f.locale === 'de-DE' && /^\d+,\d+$/.test(x)) return x.replace(',', '.');
      return null;
    case 'date': {
      if (!['en-US','en-GB'].includes(f.locale) || !/^\d{2}\/\d{2}\/\d{4}$/.test(x)) return null;
      const [a,b,y] = x.split('/');
      const [m,d] = f.locale === 'en-US' ? [a,b] : [b,a];
      const iso = y+'-'+m+'-'+d;
      const dt = new Date(iso+'T00:00:00Z');
      return Number.isFinite(+dt) && dt.toISOString().slice(0,10) === iso ? iso : null;
    }
    case 'currency': return f.currency === 'USD' && x === '$' ? 'USD' : null;
    case 'percentage_points': return x[1]-x[0];
    case 'relative_percent': return x[0] === 0 ? null : (x[1]-x[0])/x[0]*100;
    case 'prefix': return new Map([['mW',-3],['MW',6],['kHz',3]]).get(x) ?? null;
    case 'identifier': return typeof x === 'string' && /^\d+$/.test(x) ? x : null;
    case 'utc_minutes': return x[0]-x[1]; // fixed offset; same-day fixture only
    case 'comparison': return x[0]==='ge' ? x[2]>=x[1] : x[0]==='gt' ? x[2]>x[1] : x[0]==='le' ? x[2]<=x[1] : null;
    case 'placeholders': {
      const tokens = s => (s.match(/\{[a-z]+\}/g) ?? []).sort();
      return JSON.stringify(tokens(x[0]))===JSON.stringify(tokens(x[1]));
    }
    default: throw new Error('unknown fixture type');
  }
}
test('fixture boundaries and unique IDs',()=>{
  assert.equal(data.status,'synthetic_semantic_tests_only');
  assert.equal(data.human_review,'NOT_EXECUTED');
  assert.equal(data.audio_trial,'NOT_EXECUTED');
  assert.equal(data.site_publication,'NOT_AUTHORIZED');
  assert.equal(data.fixtures.length,24);
  assert.equal(new Set(data.fixtures.map(f=>f.id)).size,24);
});
for (const f of data.fixtures) test(f.id+' '+f.type,()=>assert.deepEqual(evaluate(f),f.expected));
test('invalid calendar date stays unresolved',()=>assert.equal(evaluate({type:'date',input:'02/30/2026',locale:'en-US'}),null));
test('unknown comparison stays unresolved',()=>assert.equal(evaluate({type:'comparison',input:['unknown',5,5]}),null));
test('SI scale differs by nine powers of ten',()=>assert.equal(evaluate({type:'prefix',input:'MW'})-evaluate({type:'prefix',input:'mW'}),9));
