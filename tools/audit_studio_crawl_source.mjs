// Static audit of the selected source files, not a general REP validator.
// node tools/audit_studio_crawl_source.mjs <directory containing original files>
// node tools/audit_studio_crawl_source.mjs --self-test
import {readFileSync} from "node:fs";
import {join} from "node:path";
import {createHash} from "node:crypto";
const origin="https://www.audio-reclama.ru";
const targets=["/","/en/","/en/project/abbyy.html","/en/project/braun.html","/en/project/vnukovo.html","/en/project/renessans-credit.html","/en/online-zakaz.html","/faq.html","/perevodchiki/","/chronomer-stranitcemer.html","/audio/golosovoe-privetstvie-menu-ivr.html","/audio/sozdanie-audioknig.html"];
const paths=["robots.txt","sitemap.xml","llms.txt","robots_ru.default","sitemap_ru.default"];
const fixtures=[["User-agent: *\nDisallow: /uploads/\nAllow: /uploads/demos/","Bot","/uploads/demos/a.mp3",true],["User-agent: *\nDisallow: /uploads/","Bot","/uploads/a",false],["User-agent: *\nDisallow: /\nUser-agent: Googlebot\nAllow: /","Googlebot","/abc",true],["User-agent: A\nUser-agent: B\nDisallow: /x","B","/xyz",false],["User-agent: *\nDisallow: /*?\nAllow: /x?ok$","C","/x?ok",true],["User-agent: *\nDisallow: /*?\nAllow: /x?ok$","C","/x?ok123",false],["User-agent: *\nDisallow: /equal\nAllow: /equal","C","/equal",true],["User-agent: *\nDisallow:\nUser-agent: Bot\nDisallow: /x","Other","/x",true],["User-agent: Bot\nDisallow: /a\nUser-agent: Bot\nDisallow: /b","Bot","/b",false]];
function auditRobots(raw, agent, path) {
  let groups=[],g=null,started=false;
  for(let l of raw.split(/\r?\n/)){
    l=l.split("#")[0].trim();
    const m=/^([^:]+):\s*(.*?)\s*$/.exec(l);if(!m)continue;
    const k=m[1].toLowerCase(),v=m[2];
    if(k==="user-agent"){if(!g||started){g={agents:[],rules:[]};groups.push(g);started=false}g.agents.push(v.toLowerCase());}
    else if(k==="allow"||k==="disallow"){if(g){started=true;if(v)g.rules.push({type:k,pattern:v})}}
  }
  const exact=groups.filter(g=>g.agents.includes(agent.toLowerCase()));
  const active=exact.length?exact:groups.filter(g=>g.agents.includes("*"));
  function matches(pattern){
    const anchor=pattern.endsWith("$");let p=anchor?pattern.slice(0,-1):pattern;
    const regex="^"+p.split("*").map(x=>x.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")).join(".*")+(anchor?"$":"");
    return new RegExp(regex).test(path);
  }
  const rules=active.flatMap(g=>g.rules).filter(x=>matches(x.pattern)).sort((a,b)=>b.pattern.length-a.pattern.length||Number(b.type==="allow")-Number(a.type==="allow"));
  return {allowed:!rules.length||rules[0].type==="allow",matched:rules[0]??null};
}
function locs(s){return [...s.matchAll(/<loc>\s*([^<]+?)\s*<\/loc>/g)].map(m=>m[1].replace(/&amp;/g,"&"))}
function auditSet(input){
 const [robots,sitemap,llms,legacy,legacyMap]=input,entries=locs(sitemap);
 const parsed=entries.map(url=>({url,path:url.startsWith(origin+"/")&&!url.includes("#")?url.slice(origin.length):null}));
 return {entries:entries.length,unique:new Set(entries).size,unmatched_origin:parsed.filter(x=>x.path===null).length,english_paths:parsed.filter(x=>x.path&&/^\/en(?:\/|$)/.test(x.path)).map(x=>x.path),googlebot_blocked:parsed.filter(x=>x.path!==null&&!auditRobots(robots,"Googlebot",x.path).allowed).map(x=>x.path),oai_searchbot_blocked_under_same_model:parsed.filter(x=>x.path!==null&&!auditRobots(robots,"OAI-SearchBot",x.path).allowed).map(x=>x.path),legacy_entries:locs(legacyMap).length,targets:targets.map(p=>({path:p,googlebot_allowed:auditRobots(robots,"Googlebot",p).allowed,legacy_googlebot_allowed:auditRobots(legacy,"Googlebot",p).allowed,in_sitemap:entries.includes(origin+p),llms_url_literal_present:llms.includes(origin+p)})),retired_paths:["/oplata-all.html","/kalkulyator-tsen.html"].map(p=>({path:p,googlebot_allowed:auditRobots(robots,"Googlebot",p).allowed,in_sitemap:entries.includes(origin+p),in_legacy_sitemap:locs(legacyMap).includes(origin+p)}))};
}
function selfTest(){const results=fixtures.map(([r,a,p,e],i)=>({id:i+1,expected:e,actual:auditRobots(r,a,p).allowed}));if(results.some(t=>t.actual!==t.expected))throw Error("fixture failure");return results}
const fixtureResults=selfTest();
const dir=process.argv[2];
if(dir==="--self-test"){console.log(JSON.stringify({fixtures:fixtureResults},null,2));}
else if(!dir){console.error("Provide source directory or --self-test");process.exitCode=2;}
else{const bytes=paths.map(p=>readFileSync(join(dir,p)));console.log(JSON.stringify({files:paths.map((path,i)=>({path,sha256:createHash("sha256").update(bytes[i]).digest("hex")})),snapshot:auditSet(bytes.map(b=>b.toString("utf8"))),fixtures:fixtureResults},null,2));}
