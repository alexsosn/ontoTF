import {FACETS,prepare,search,readState,writeState,nativeLabel,localId} from './search.mjs';
const $=id=>document.getElementById(id);
const el=(tag,value,attrs={})=>{const n=document.createElement(tag);if(value!=null)n.textContent=value;for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);return n};
const labels={corpus:'Corpus',version:'Declared TF/catalog version',kind:'Mapping kind',node:'Node scope',feature:'Feature / guard',ontology:'Ontology',relation:'Relation'};
const relations={exact:'Exact',close:'Close',narrower:'Native category narrower than target',broader:'Native category broader than target',related:'Related',ambiguous:'Unresolved candidate', 'native-only':'Native-only',unsupported:'Unsupported'};
const display=(f,v)=>v==='@none'?(f==='ontology'?'No target':'Not specified'):v==='@wildcard'?'Any version (wildcard)':f==='relation'?(relations[v]??v):v;
const plural=(n,noun)=>n+' '+noun+(n===1?'':'s');
let state=readState(location.search),index,data;
const expandedFacets=new Set(['corpus','ontology','relation']);
const button=(value,fn)=>{const b=el('button',value,{type:'button'});b.addEventListener('click',fn);return b};
const url=patch=>writeState({...state,...patch})||'./';
function change(patch,{replace=false,focus=false}={}){
  const fromList=Boolean(patch.detail&&!state.detail&&!replace);
  state={...state,...patch};history[replace?'replaceState':'pushState']({fromList},'',url({}));render();
  if(focus) $('results').focus();
}
function link(value,patch){const a=el('a',value,{href:url(patch)});a.addEventListener('click',e=>{if(e.button||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;e.preventDefault();change(patch);});return a;}
function external(value,href){
  try{const u=new URL(href);if(['http:','https:'].includes(u.protocol))return el('a',value,{href:u.href});}catch{}
  return el('span',value);
}
function row(dl,k,v){dl.append(el('dt',k),el('dd',v==null?'Not specified':String(v)))}
function targetLine(r){return (r.a.target===null?'No target':r.t.ontology+': '+localId(r.a.target))+' — '+(relations[r.a.relation]??r.a.relation)}
function renderDetail(group){
  const d=$('detail');d.replaceChildren();d.hidden=false;document.querySelector('.layout').hidden=true;
  const back=button('Back to results',()=>{if(history.state?.fromList){history.back();return}const id=group.selector.id;change({detail:''},{replace:true});(document.getElementById(id)??$('results')).focus()});d.append(back,el('h2',nativeLabel(group.selector),{id:'detail-title'}),button('Copy link',()=>copyText(location.href,'copy-status')));
  const s=group.selector,dl=el('dl');
  for(const [k,v] of [['Corpus',s.corpus],['Version',display('version',s.corpus_version??'@wildcard')],['Kind',s.kind],['Node',s.node],['Feature',s.feature],['Value',s.value],['From',s.from_node],['To',s.to_node]]){
    // Omit fields that do not apply; keep an open scope or endpoint visible.
    const open=s.kind==='edge'?['From','To']:['feature','value'].includes(s.kind)?['Node']:[];
    if(v!=null||open.includes(k))row(dl,k,v);
  }
  d.append(dl);
  if(s.kind==='node'&&s.feature!==null)d.append(el('p','Guard: only nodes with populated '+s.feature+'.'));
  if(s.kind==='entity')d.append(el('p','Individual-entity declaration; no identity verification is implied by this view.'));
  d.append(el('p','All declarations for this versioned selector, including those outside the current filters.'));
  for(const r of group.all){
    const a=el('article');a.append(el('h3',targetLine(r)));
    if(r.a.target!==null){a.append(el('p','Target IRI (label metadata not collected):'),external(r.a.target,r.a.target));a.append(button('Copy IRI',()=>copyText(r.a.target,'copy-status')));}
    a.append(el('h3','Justification'),el('p',r.a.note??'No note recorded.'),el('h3','Evidence'));
    a.append(r.a.evidence?external(r.a.evidence,r.a.evidence):el('p','No evidence link recorded.'));
    const l=r.a.locator;
    a.append(el('p','Source: '+r.a.source));
    if(/^[a-f0-9]{40}$/.test(l.commit)&&/^src\/ontotf\/mappings\/[a-z][a-z0-9_-]*\.xml$/.test(l.path)){
      const p=el('p');p.append(external('Source XML · map element '+l.map_index,'https://github.com/alexsosn/ontoTF/blob/'+l.commit+'/'+l.path));a.append(p);
    }
    d.append(a);
  }
  d.append(el('p','',{id:'copy-status',role:'status'}));
}
async function copyText(value,status){try{await navigator.clipboard.writeText(value);$(status).textContent='Copied.'}catch{$(status).textContent='Copy unavailable; select the text or copy the browser address.'}}
function render(){
  const result=search(index,state),pageSize=state.size,max=Math.max(1,Math.ceil(result.groups.length/pageSize));
  if(state.page>max){state.page=max;history.replaceState(history.state,'',url({}));}
  $('query').value=state.q;$('exact').checked=state.exact;$('sort').value=state.sort;$('size').value=String(state.size);
  const showingDetail=Boolean(state.detail&&index.all.has(state.detail));
  document.querySelector('.skip').setAttribute('href',showingDetail?'#detail':'#results');$('search-form').hidden=showingDetail;$('active').hidden=showingDetail;
  const active=$('active');active.replaceChildren();
  for(const f of FACETS)for(const v of state[f])active.append(button(labels[f]+': '+display(f,v)+' ×',()=>change({[f]:state[f].filter(x=>x!==v),page:1,detail:''})));
  if(state.q||state.exact||FACETS.some(f=>state[f].length))active.append(button('Clear all',()=>change(readState(''))));
  const fs=$('facets');fs.replaceChildren();
  for(const f of FACETS){
    const section=el('details');section.open=expandedFacets.has(f)||state[f].length>0;section.append(el('summary',labels[f]));
    section.addEventListener('toggle',()=>{if(section.isConnected){if(section.open)expandedFacets.add(f);else expandedFacets.delete(f)}});
    const field=el('fieldset',null,{'aria-label':labels[f]});
    for(const [v,count] of Object.entries(result.facets[f])){
      const label=el('label'),input=el('input',null,{type:'checkbox'});input.checked=state[f].includes(v);
      input.addEventListener('change',()=>{change({q:$('query').value,[f]:input.checked?[...state[f],v]:state[f].filter(x=>x!==v),page:1,detail:''});const next=[...$('facets').querySelectorAll('input')].find(x=>x.dataset.f===f&&x.dataset.v===v);next?.focus()});
      input.dataset.f=f;input.dataset.v=v;label.append(input,el('span',display(f,v)),el('small',count));field.append(label);
    }section.append(field);fs.append(section);
  }
  $('status').textContent=plural(result.groups.length,'native selector')+' · '+plural(result.assertionCount,'matching declaration')+(result.groups.length?' · Page '+state.page+' of '+max:'');
  const list=$('list');list.replaceChildren();
  if(!result.groups.length)list.append(el('p','No matching declarations. Try removing filters or changing the search. Absence of a declaration does not establish absence in the corpus.'));
  for(const g of result.groups.slice((state.page-1)*pageSize,state.page*pageSize)){
    const card=el('article');card.append(el('small',g.selector.corpus+' · '+display('version',g.selector.corpus_version??'@wildcard')+' · '+g.selector.kind));
    const h=el('h3'),a=link(nativeLabel(g.selector),{detail:g.selector.id});a.id=g.selector.id;h.append(a);card.append(h);
    const ul=el('ul');for(const r of g.matched)ul.append(el('li',targetLine(r)));card.append(ul);
    if(g.all.length>g.matched.length)card.append(el('p',String(g.all.length-g.matched.length)+' additional declaration(s) outside filters.',{class:'muted'}));
    list.append(card);
  }
  const pager=$('pagination');pager.replaceChildren();
  for(const [label,p,disabled] of [['Previous',state.page-1,state.page===1],['Next',state.page+1,state.page===max]]){
    const b=button(label,()=>change({page:p,detail:''},{focus:true}));b.disabled=disabled;pager.append(b);
  }
  const group=index.all.get(state.detail);
  if(state.detail&&group){renderDetail({selector:group[0].s,all:group});$('detail').focus();}
  else{document.querySelector('.layout').hidden=false;$('detail').hidden=true;if(state.detail){$('status').textContent='Requested selector is not in this snapshot. '+$('status').textContent;}}
}
$('search-form').addEventListener('submit',e=>{e.preventDefault();if(index)change({q:$('query').value,exact:$('exact').checked,page:1,detail:''},{focus:true})});
$('exact').addEventListener('change',()=>{if(index)change({q:$('query').value,exact:$('exact').checked,page:1,detail:''})});
$('sort').addEventListener('change',()=>{if(index)change({sort:$('sort').value,page:1})});
$('size').addEventListener('change',()=>{if(index)change({size:Number($('size').value),page:1})});
$('share').addEventListener('click',()=>copyText(location.href,'share-status'));
$('apply').addEventListener('click',()=>{$('filter-panel').open=false;$('results').focus()});
window.addEventListener('popstate',()=>{if(index){const previous=state.detail;state=readState(location.search);render();if(previous&&!state.detail)(document.getElementById(previous)??$('results')).focus()}});
if(matchMedia('(max-width:680px)').matches)$('filter-panel').open=false;
try{
  const response=await fetch('catalog.json');if(!response.ok)throw Error('HTTP '+response.status);
  data=await response.json();index=prepare(data);
  $('snapshot').textContent='Catalog commit '+data.manifest.source_commit.slice(0,12)+' · Declared mappings, not measured coverage.';
  render();
}catch(e){$('status').textContent='Unable to load the mapping catalog. Reload the page or download the JSON. '+e.message;}
