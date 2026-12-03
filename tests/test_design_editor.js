"use strict";
const test=require("node:test"), assert=require("node:assert/strict");
const M=require("../scripts/design_editor.js");
test("legacy rotation defaults to zero; midpoint matches compiler",()=>{
 const p=M.demo();const s=M.sample(p,30).filter(l=>l.id==="card");
 assert.equal(p.states[0].layers[1].rotation,0);
 assert.deepEqual(s.map(l=>[l.x,l.rotation,l.opacity,l.variant]),[[214,15,.5,"out"],[214,15,.5,"in"]]);
});
test("edit is immutable and rejects invalid properties",()=>{
 const p=M.demo(),q=M.edit(p,0,"card",{x:120,rotation:90});
 assert.equal(q.states[0].layers[1].x,120);assert.equal(p.states[0].layers[1].x,48);
 for(const patch of [{width:0},{opacity:1.5},{x:NaN},{rotation:Infinity}])assert.throws(()=>M.edit(p,0,"card",patch));
});
test("insert exact interpolated geometry; reject ambiguous crossfade",()=>{
 const p=M.demo();assert.throws(()=>M.insert(p,30));
 p.states[1].layers[1].token="blue";
 const q=M.insert(p,30);assert.equal(q.states[1].layers[1].x,214);
 assert.equal(q.states[1].layers[1].rotation,15);assert.equal(M.removeFrame(q,30).states.length,2);
 assert.throws(()=>M.removeFrame(p,0));assert.throws(()=>M.removeFrame(p,60));
});
test("layer CRUD and order; no duplicates",()=>{
 const p=M.demo(),q=M.changeLayer(p,0,"extra","add");
 assert.deepEqual(q.states[0].layers.map(l=>l.id),["background","card","extra"]);
 const r=M.changeLayer(q,0,"extra","down");assert.deepEqual(r.states[0].layers.map(l=>l.id),["background","extra","card"]);
 assert.equal(M.changeLayer(r,0,"extra","delete").states[0].layers.length,2);
 assert.throws(()=>M.changeLayer(p,0,"card","add"));
});
test("roundtrip and hostile import",()=>{
 const p=M.demo();assert.deepEqual(M.validate(JSON.parse(JSON.stringify(p))),p);
 for(const mutate of [q=>q.states[0].layers[0].token="constructor",q=>q.states[0].layers[0].id="<script>",q=>q.states[0].layers[0].x=NaN,q=>q.states[1].frame=0,q=>q.tokens.blue="url(external)",q=>q.assets={evil:{kind:"html",sha256:"a".repeat(64)}}]){
 const q=M.demo();mutate(q);assert.throws(()=>M.validate(q));
 }
});
