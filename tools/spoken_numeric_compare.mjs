// SC-070: compare explicit numeric meaning annotations, not natural language.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const units = new Map([
  ['mW',['POWER',-3]],['W',['POWER',0]],['kW',['POWER',3]],['MW',['POWER',6]],
  ['Hz',['FREQUENCY',0]],['kHz',['FREQUENCY',3]],['MHz',['FREQUENCY',6]],
  ['%',['PERCENT',0]],['pp',['PERCENTAGE_POINT',0]],
]);
const currencies = new Set(['USD','EUR','GBP','RUB','JPY','CAD','AUD']);
const ops = new Set(['eq','lt','le','gt','ge']);
function require(ok,label){if(!ok)throw new Error(label);}
function fields(o,keys){
  require(o!==null&&typeof o==='object'&&!Array.isArray(o)&&
    JSON.stringify(Object.keys(o).sort())===JSON.stringify([...keys].sort()),'FIELDS');
}
function number(c,p){
  require(typeof c==='string'&&/^-?(0|[1-9]\d{0,99})$/.test(c),'COEFFICIENT');
  require(Number.isInteger(p)&&Math.abs(p)<=100,'POWER');
  c=BigInt(c);if(c===0n)return ['0',0];
  while(c%10n===0n){c/=10n;p++;}
  return [String(c),p];
}
function date(s){
  require(typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&s.slice(0,4)!=='0000','DATE');
  const dt=new Date(s+'T00:00:00Z');
  require(Number.isFinite(+dt)&&dt.toISOString().slice(0,10)===s,'DATE');
  return s;
}
function annotate(x){
  require(x&&typeof x==='object'&&!Array.isArray(x),'ANNOTATION');
  switch(x.kind){
    case 'quantity':{
      fields(x,['kind','coefficient','power10','unit','operator','precision']);
      const u=units.get(x.unit);
      require(u&&ops.has(x.operator),'UNIT_OR_OPERATOR');
      require(Number.isInteger(x.power10)&&Math.abs(x.power10)<=90,'POWER');
      require(['VALUE_ONLY','PRESERVE_LAST_PLACE'].includes(x.precision),'PRECISION');
      const p=x.power10+u[1];
      return ['quantity',u[0],x.operator,x.precision,number(x.coefficient,p),
        x.precision==='PRESERVE_LAST_PLACE'?p:null];
    }
    case 'date':fields(x,['kind','iso']);return ['date',date(x.iso)];
    case 'currency':
      fields(x,['kind','currency','coefficient','power10']);
      require(currencies.has(x.currency),'CURRENCY');
      return ['currency',x.currency,number(x.coefficient,x.power10)];
    case 'identifier':
      fields(x,['kind','value']);
      require(typeof x.value==='string'&&/^\d{1,100}$/.test(x.value),'IDENTIFIER');
      return ['identifier',x.value];
    default:throw new Error('UNSUPPORTED_KIND');
  }
}
export function compare(before,after){
  if(before===null||after===null)return 'HOLD_UNRESOLVED';
  try{return JSON.stringify(annotate(before))===JSON.stringify(annotate(after))?
    'MATCH_DECLARED':'DIFFERENT_DECLARED';}
  catch{return 'HOLD_INVALID_OR_UNSUPPORTED';}
}
export function evaluate(input){
  fields(input,['schema','classification','source_revision','target_revision','required_ids','rows']);
  require(input.schema==='studio/spoken-numeric-comparison/1','SCHEMA');
  require(['SYNTHETIC_ILLUSTRATION','PRIVATE_ANNOTATIONS_DECLARED'].includes(input.classification),'CLASSIFICATION');
  const id=s=>typeof s==='string'&&/^[A-Za-z0-9][A-Za-z0-9_-]{0,95}$/.test(s);
  require(id(input.source_revision)&&id(input.target_revision),'REVISION');
  const ids=input.required_ids;
  require(Array.isArray(ids)&&ids.length>0&&ids.length<=10000&&ids.every(id)&&new Set(ids).size===ids.length,'REQUIRED_IDS');
  require(Array.isArray(input.rows)&&input.rows.length<=ids.length,'ROWS');
  const rows=new Map(), required=new Set(ids);
  for(const r of input.rows){
    fields(r,['id','before','after']);
    require(required.has(r.id)&&!rows.has(r.id),'ROW_ID');
    rows.set(r.id,compare(r.before,r.after));
  }
  const results=ids.map(id=>({id,status:rows.get(id)??'HOLD_MISSING'}));
  const counts={};
  for(const r of results)counts[r.status]=(counts[r.status]??0)+1;
  return {schema:'studio/spoken-numeric-comparison-result/1',classification:input.classification,
    source_revision:input.source_revision,target_revision:input.target_revision,required:ids.length,results,counts,
    status:results.some(r=>r.status==='DIFFERENT_DECLARED')?'DECLARED_MISMATCH':
      results.every(r=>r.status==='MATCH_DECLARED')?'ALL_DECLARED_MATCH':'HOLD',
    annotations_verified:false,required_unit_coverage_verified:false,
    language_review:'NOT_EXECUTED',audio_trial:'NOT_EXECUTED',production_release:'NOT_AUTHORIZED'};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    require(process.argv.length===3||(process.argv.length===4&&process.argv[3]==='--private-local'),'USAGE');
    const data=JSON.parse(readFileSync(process.argv[2],'utf8'));
    require(data.classification!=='PRIVATE_ANNOTATIONS_DECLARED'||process.argv[3]==='--private-local','PRIVATE_LOCAL_REQUIRED');
    const result=evaluate(data);console.log(JSON.stringify(result,null,2));
    process.exitCode=result.status==='ALL_DECLARED_MATCH'?0:1;
  }catch{console.log(JSON.stringify({status:'HOLD_INVALID_INPUT',production_release:'NOT_AUTHORIZED'}));process.exitCode=2;}
}
