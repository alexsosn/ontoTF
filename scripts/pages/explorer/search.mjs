export const FACETS=['corpus','version','kind','node','feature','ontology','relation'];
const text=x=>x==null?'':String(x);
const fold=x=>text(x).toLowerCase();
const cmp=(a,b)=>a<b?-1:a>b?1:0;
export function nativeLabel(s){
  if(s.kind==='edge') return [s.from_node??'any source',s.feature,s.to_node??'any target'].join(' → ')+(s.value==null?'':' = '+s.value);
  if(s.kind==='node') return s.node+(s.feature==null?'':' [populated '+s.feature+']');
  return [s.node,s.feature].filter(x=>x!=null).join('.')+(s.value==null?'':' = '+s.value);
}
export function localId(iri){
  return iri==null?'':iri.split(/[#/:]/).at(-1)||iri;
}
export function prepare(data){
  if(data.manifest.schema_version!==1) throw Error('Unsupported catalog version');
  const selectors=new Map(data.selectors.map(s=>[s.id,s]));
  const targets=new Map(data.targets.map(t=>[t.iri,t]));
  const records=data.assertions.map(a=>{
    const s=selectors.get(a.selector_id), t=targets.get(a.target);
    if(!s || (a.target!==null&&!t)) throw Error('Invalid catalog reference');
    const facets={corpus:s.corpus,version:s.corpus_version??'@wildcard',kind:s.kind,node:s.node??'@none',feature:s.feature??'@none',ontology:t?.ontology??'@none',relation:a.relation};
    const strong=[s.corpus,s.node,s.feature,s.value,s.from_node,s.to_node,nativeLabel(s),[s.node,s.feature].filter(x=>x!=null).join('.'),a.target,localId(a.target)].filter(x=>x!=null);
    const names=[t?.label,...(t?.synonyms??[])].filter(x=>typeof x==='string');
    const primary=[...strong,...names,...Object.values(facets)].map(fold).join(' ');
    const secondary=fold([a.note,a.evidence,a.source].filter(Boolean).join(' '));
    return {s,a,t,facets,strong,names,primary,secondary};
  });
  const all=new Map();
  for(const record of records){
    if(!all.has(record.s.id)) all.set(record.s.id,[]);
    all.get(record.s.id).push(record);
  }
  return {records,all};
}
function relevance(record,q,exact){
  if(!q) return 1;
  if(record.strong.includes(q)||record.names.includes(q)) return 4;
  if(exact) return 0;
  const query=fold(q);
  if(record.strong.some(x=>fold(x)===query)||record.names.some(x=>fold(x)===query)) return 3;
  const terms=query.split(/\s+/);
  if(terms.every(x=>record.primary.includes(x))) return 2;
  if(terms.every(x=>(record.primary+' '+record.secondary).includes(x))) return 1;
  return 0;
}
export function search(index,state={}){
  const q=(state.q??'').trim();
  const candidates=index.records.map(r=>({r,score:relevance(r,q,state.exact)})).filter(x=>x.score);
  const passes=(r,skip)=>FACETS.every(f=>f===skip||!(state[f]?.length)||state[f].includes(r.facets[f]));
  const groups=new Map();
  let assertionCount=0;
  for(const {r,score} of candidates){
    if(!passes(r)) continue;
    if(!groups.has(r.s.id)) groups.set(r.s.id,{selector:r.s,matched:[],all:index.all.get(r.s.id),score});
    const group=groups.get(r.s.id);group.matched.push(r);group.score=Math.max(group.score,score);assertionCount++;
  }
  const facets={};
  for(const f of FACETS){
    const values=new Map(index.records.map(r=>[r.facets[f],new Set()]));
    for(const v of state[f]??[]) if(!values.has(v)) values.set(v,new Set());
    for(const {r} of candidates) if(passes(r,f)) values.get(r.facets[f]).add(r.s.id);
    facets[f]=Object.fromEntries([...values].sort(([a],[b])=>cmp(a,b)).map(([v,ids])=>[v,ids.size]));
  }
  const sorted=[...groups.values()].sort((a,b)=>{
    const byNative=cmp(nativeLabel(a.selector),nativeLabel(b.selector));
    const byCorpus=cmp(a.selector.corpus,b.selector.corpus);
    return (state.sort==='native'?byNative||byCorpus:state.sort==='corpus'?byCorpus||byNative:b.score-a.score||byCorpus||byNative)||cmp(a.selector.id,b.selector.id);
  });
  return {groups:sorted,assertionCount,facets};
}
export function readState(query){
  const p=new URLSearchParams(query);
  const n=Number(p.get('page'));
  return {q:p.get('q')??'',exact:p.get('exact')==='1',sort:['native','corpus'].includes(p.get('sort'))?p.get('sort'):'relevance',size:p.get('size')==='50'?50:25,page:Number.isSafeInteger(n)&&n>0?n:1,detail:p.get('detail')??'',...Object.fromEntries(FACETS.map(f=>[f,[...new Set(p.getAll(f))]]))};
}
export function writeState(state){
  const p=new URLSearchParams();
  if(state.q) p.set('q',state.q);
  if(state.exact) p.set('exact','1');
  for(const f of FACETS) for(const v of state[f]??[]) p.append(f,v);
  if(['native','corpus'].includes(state.sort)) p.set('sort',state.sort);
  if(state.size===50) p.set('size','50');
  if(state.page>1) p.set('page',String(state.page));
  if(state.detail) p.set('detail',state.detail);
  return p.toString()?'?'+p.toString():'';
}
