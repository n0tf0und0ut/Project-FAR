"use strict";
function controls(){
 const assert=(v,m)=>{if(!v)throw Error(m)};
 const partitions=n=>{const out=[];function rec(a){if(a.length===n){out.push(a);return}for(let i=0;i<=1+Math.max(...a);i++)rec([...a,i])}rec([0]);return out};
 const refines=(a,b)=>a.every((v,i)=>a.every((w,j)=>v!==w||b[i]===b[j]));
 const sizes=[2,3,4,5,6].map(n=>{let p=partitions(n),minima=p.filter(a=>p.every(b=>refines(a,b)&&refines(b,a)));assert(minima.length===0,"universal minimum");assert(p.every(b=>p.filter(a=>refines(a,b)&&p.every(c=>!refines(c,b)||refines(c,a))).length===1),"unique quotient");return {n,partitions:p.length,universal_minima:minima.length,contracts_unique_minimum:p.length}});
 const mean=a=>[0,1].map(k=>a.reduce((s,v)=>s+v[k],0)/a.length);
 const transform=(z,t,reflect=false)=>{let [x,y]=z;if(reflect)y=-y;return [2.3*(Math.cos(t)*x-Math.sin(t)*y)+3,2.3*(Math.sin(t)*x+Math.cos(t)*y)-4]};
 function fit(a,b){
  const ma=mean(a),mb=mean(b), ac=a.map(v=>v.map((x,i)=>x-ma[i])),bc=b.map(v=>v.map((x,i)=>x-mb[i]));
  let scale=Math.sqrt(bc.reduce((s,v)=>s+v[0]**2+v[1]**2,0)/ac.reduce((s,v)=>s+v[0]**2+v[1]**2,0));
  const candidates=[false,true].map(reflect=>{let c=0,s=0;for(let i=0;i<a.length;i++){let [x,y]=ac[i];if(reflect)y=-y;let [u,v]=bc[i];c+=u*x+v*y;s+=v*x-u*y}let t=Math.atan2(s,c);const apply=z=>{let x=z[0]-ma[0],y=(z[1]-ma[1])*(reflect?-1:1);return [mb[0]+scale*(Math.cos(t)*x-Math.sin(t)*y),mb[1]+scale*(Math.sin(t)*x+Math.cos(t)*y)]};let error=a.reduce((s,z,i)=>s+apply(z).reduce((q,x,k)=>q+(x-b[i][k])**2,0),0);return {apply,error}});return candidates.sort((a,b)=>a.error-b.error)[0].apply;
 }
 const train=Array.from({length:100},(_,i)=>[Math.sin(i*.31)*2,Math.cos(i*.73)*3]);
 const test=Array.from({length:100},(_,i)=>[Math.sin((i+100)*.31)*2,Math.cos((i+100)*.73)*3]);
 let geometry=[false,true].map(reflection=>{let t=.83;let f=fit(train,train.map(z=>transform(z,t,reflection)));let err=Math.max(...test.map(z=>Math.hypot(...f(z).map((v,i)=>v-transform(z,t,reflection)[i]))));assert(err<1e-10,"held-out fit");return {reflection,train:100,test:100,max_error:err}});
 // Same internal coordinates and factual observation, different downstream inference.
 const worlds=[[0,0],[0,1],[1,0],[1,1]],rows=worlds.map(([p,q])=>({p,q,fact_A:p,fact_B:p,infer_A:p&&q,infer_B:p||q}));
 const facts=rows.filter(r=>r.fact_A===r.fact_B).length,inferences=rows.filter(r=>r.infer_A===r.infer_B).length;
 assert(facts===4&&inferences===2,"inference witness");
 const compressed=worlds.map(([p,q])=>({z:p,behavior:q}));let collisions=0;for(let i=0;i<compressed.length;i++)for(let j=i+1;j<compressed.length;j++)if(compressed[i].z===compressed[j].z&&compressed[i].behavior!==compressed[j].behavior)collisions++;
 assert(collisions===2,"collision control");
 return {status:"DEVELOPMENT_CONTROLS_PASS",scope:"synthetic; no LLM, external or FAR product utility claim",partition_controls:sizes,geometry_controls:geometry,exact_inference_counterexample:{rows,fact_agreement:facts,inference_agreement:inferences,total:4},omitted_parameter_collisions:collisions};
}
console.log(JSON.stringify(controls(), null, 2));
