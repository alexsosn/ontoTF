import test from 'node:test';
import assert from 'node:assert/strict';
import {prepare, search, readState, writeState} from '../../scripts/pages/explorer/search.mjs';

const data = {
  manifest:{schema_version:1},
  selectors:[
    {id:'s1',corpus:'bhsa',corpus_version:'2021',kind:'value',node:'word',feature:'sp',value:'nmpr',from_node:null,to_node:null},
    {id:'s2',corpus:'bhsa',corpus_version:'2021',kind:'value',node:'lex',feature:'sp',value:'nmpr',from_node:null,to_node:null},
    {id:'s3',corpus:'tlhdig-tf',corpus_version:null,kind:'edge',node:null,feature:'joined',value:'direct',from_node:'fragment',to_node:'fragment'},
    {id:'s4',corpus:'bhsa',corpus_version:'2021',kind:'value',node:'word',feature:'sp',value:'š',from_node:null,to_node:null},
  ],
  targets:[{iri:'urn:a:Noun',ontology:'A'},{iri:'urn:b:Noun',ontology:'B'}],
  assertions:[
    {id:'a1',selector_id:'s1',target:'urn:a:Noun',relation:'exact',note:null},
    {id:'a2',selector_id:'s1',target:'urn:b:Noun',relation:'related',note:null},
    {id:'a3',selector_id:'s2',target:'urn:b:Noun',relation:'exact',note:'nmpr is a native code'},
    {id:'a4',selector_id:'s3',target:null,relation:'native-only',note:null},
    {id:'a5',selector_id:'s4',target:null,relation:'ambiguous',note:'nmpr is different'},
  ],
};
const index=prepare(data);
test('AND across facets is evaluated on one assertion, with group counts',()=>{
  let result=search(index,{ontology:['B'],relation:['exact']});
  assert.deepEqual(result.groups.map(g=>g.selector.id),['s2']);
  result=search(index,{ontology:['A','B']});
  assert.equal(result.groups.length,2);
  assert.equal(result.assertionCount,3);
  assert.equal(result.groups.find(g=>g.selector.id==='s1').matched.length,2);
  assert.equal(result.facets.ontology.A,1);
});
test('unmatched siblings are explicitly available; facets count groups',()=>{
  const result=search(index,{relation:['exact']});
  const group=result.groups.find(g=>g.selector.id==='s1');
  assert.equal(group.matched.length,1);
  assert.equal(group.all.length,2);
  assert.equal(result.facets.ontology.B,1);
  assert.equal(result.facets.relation.related,1);
});
test('exact native code precedes notes and scopes are preserved',()=>{
  const result=search(index,{q:'nmpr'});
  assert.equal(result.groups.at(-1).selector.id,'s4');
  assert.deepEqual(search(index,{q:'word.sp = nmpr',exact:true}).groups.map(g=>g.selector.id),['s1']);
  assert.equal(search(index,{q:'š'}).groups[0].selector.id,'s4');
  assert.equal(search(index,{q:'urn:a:Noun',exact:true}).assertionCount,1);
  assert.equal(search(index,{q:'urn:a:noun',exact:true}).assertionCount,0);
});
test('targetless and wildcard are independent explicit facets',()=>{
  const result=search(index,{ontology:['@none'],version:['@wildcard']});
  assert.equal(result.groups.length,1);
  assert.equal(result.groups[0].selector.id,'s3');
});
test('URL state preserves Unicode, repeated filters, selected group and page',()=>{
  const state={q:'š & nmpr',corpus:['bhsa','tlhdig-tf'],ontology:['@none'],exact:true,page:3,detail:'s4'};
  const restored=readState(writeState(state));
  for(const [k,v] of Object.entries(state)) assert.deepEqual(restored[k],v);
  assert.equal(readState('?page=-7').page,1);
  assert.equal(readState('?page=Infinity').page,1);
});

test('sort choice and page size are shareable and do not alter grouping',()=>{
  const relevance=search(index,{q:'nmpr'});
  const alphabetical=search(index,{q:'nmpr',sort:'native'});
  assert.equal(relevance.groups.at(-1).selector.id,'s4');
  assert.equal(alphabetical.groups[0].selector.id,'s2');
  assert.equal(alphabetical.assertionCount,relevance.assertionCount);
  const state=readState(writeState({sort:'native',size:50,page:2}));
  assert.equal(state.sort,'native');
  assert.equal(state.size,50);
  assert.equal(state.page,2);
  assert.equal(readState('?sort=bogus&size=1000000').sort,'relevance');
  assert.equal(readState('?sort=bogus&size=1000000').size,25);
});
