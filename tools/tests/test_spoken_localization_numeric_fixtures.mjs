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


// SC-070: typed annotations, not speech acceptance.
import { compare, evaluate as compareDeclared } from '../spoken_numeric_compare.mjs';
const typed = JSON.parse(readFileSync(new URL('../examples/spoken_numeric_comparison.synthetic.json', import.meta.url), 'utf8'));
const expected = {"Q01":"DIFFERENT_DECLARED","Q02":"MATCH_DECLARED","Q03":"DIFFERENT_DECLARED","Q04":"MATCH_DECLARED","Q05":"DIFFERENT_DECLARED","Q06":"DIFFERENT_DECLARED","Q07":"DIFFERENT_DECLARED","Q08":"HOLD_INVALID_OR_UNSUPPORTED","Q09":"DIFFERENT_DECLARED","Q10":"DIFFERENT_DECLARED","Q11":"DIFFERENT_DECLARED","Q12":"HOLD_INVALID_OR_UNSUPPORTED","Q13":"MATCH_DECLARED","Q14":"MATCH_DECLARED","Q15":"DIFFERENT_DECLARED","Q16":"DIFFERENT_DECLARED","Q17":"HOLD_INVALID_OR_UNSUPPORTED","Q18":"HOLD_UNRESOLVED","Q19":"HOLD_INVALID_OR_UNSUPPORTED","Q20":"MATCH_DECLARED"};
for (const row of typed.rows) test('SC-070 '+row.id,()=>assert.equal(compare(row.before,row.after),expected[row.id]));
test('SC-070 denominator and missing states',()=>{
 const r=compareDeclared(typed);assert.deepEqual(r.counts,{"DIFFERENT_DECLARED":10,"MATCH_DECLARED":5,"HOLD_INVALID_OR_UNSUPPORTED":4,"HOLD_UNRESOLVED":1,"HOLD_MISSING":1});
 assert.equal(r.required,21);assert.equal(r.results.at(-1).status,'HOLD_MISSING');
 assert.equal(r.status,'DECLARED_MISMATCH');assert.equal(r.annotations_verified,false);
 assert.equal(r.required_unit_coverage_verified,false);assert.equal(r.production_release,'NOT_AUTHORIZED');
});
test('SC-070 duplicate or unassigned rows fail',()=>{
 assert.throws(()=>compareDeclared({...typed,rows:[typed.rows[0],typed.rows[0]]}));
 assert.throws(()=>compareDeclared({...typed,rows:[{...typed.rows[0],id:'UNKNOWN'}]}));
});
test('SC-070 all matching declarations still do not release recording',()=>{
 const row=typed.rows.find(x=>x.id==='Q02');
 const r=compareDeclared({...typed,required_ids:[row.id],rows:[row]});
 assert.equal(r.status,'ALL_DECLARED_MATCH');assert.equal(r.production_release,'NOT_AUTHORIZED');
});
