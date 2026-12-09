import * as T from 'three';
const N=128;
function tex(data){const t=new T.DataTexture(data,N,N);t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;t.needsUpdate=true;return t}
export function wovenMaterial(color=0x41657b){
 const h=(x,y)=>.5+.19*Math.sin(x*Math.PI/2)*Math.cos(y*Math.PI)+.16*Math.sin(y*Math.PI/2)*Math.cos(x*Math.PI);
 const rough=new Uint8Array(N*N*4),normal=new Uint8Array(N*N*4),albedo=new Uint8Array(N*N*4);
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=(y*N+x)*4,a=h(x,y),n=new T.Vector3(-(h(x+1,y)-h(x-1,y))*.35,-(h(x,y+1)-h(x,y-1))*.35,1).normalize();normal.set([Math.round((n.x*.5+.5)*255),Math.round((n.y*.5+.5)*255),Math.round((n.z*.5+.5)*255),255],i);rough.set([220,Math.round(195+30*a),0,255],i);const v=Math.round(205+35*a);albedo.set([v,v,v,255],i)}
 const map=tex(albedo);map.colorSpace=T.SRGBColorSpace;const nm=tex(normal),rm=tex(rough);for(const t of [map,nm,rm])t.repeat.set(8,12);
 return new T.MeshPhysicalMaterial({color,map,normalMap:nm,roughnessMap:rm,roughness:.95,metalness:0,sheen:1,sheenColor:new T.Color(color),sheenRoughness:.85,side:T.DoubleSide});
}
export function capsuleProject(p,a,b,r){
 const d=b.clone().sub(a),t=T.MathUtils.clamp(p.clone().sub(a).dot(d)/Math.max(d.lengthSq(),1e-12),0,1),c=a.clone().addScaledVector(d,t),n=p.clone().sub(c),len=n.length();
 if(len>=r)return false;if(len<1e-8)n.set(0,0,1);else n.divideScalar(len);p.copy(c).addScaledVector(n,r);return true;
}
export const COLS=13,ROWS=15;
export function fabric(t){
 const dt=1/120,L=.04,n=COLS*ROWS,p=Array.from({length:n},(_,i)=>new T.Vector3((i%COLS-(COLS-1)/2)*L,-Math.floor(i/COLS)*L,.19)),rest=p.map(x=>x.clone()),old=p.map(x=>x.clone()),edges=[];
 for(let y=0;y<ROWS;y++)for(let x=0;x<COLS;x++){const i=y*COLS+x;if(x+1<COLS)edges.push([i,i+1,L,1]);if(y+1<ROWS)edges.push([i,i+COLS,L,1]);if(x+1<COLS&&y+1<ROWS)edges.push([i,i+COLS+1,L*Math.SQRT2,.8]);if(x&&y+1<ROWS)edges.push([i,i+COLS-1,L*Math.SQRT2,.8]);if(x+2<COLS)edges.push([i,i+2,2*L,.25]);if(y+2<ROWS)edges.push([i,i+2*COLS,2*L,.25])}
 const a=new T.Vector3(0,-.08,0),b=new T.Vector3(0,-.35,0);let contacts=0;
 for(let step=0;step<Math.floor(T.MathUtils.clamp(t,0,5)*120);step++){
  for(let i=COLS;i<n;i++){const x=p[i].clone();p[i].add(x.clone().sub(old[i]).multiplyScalar(.98));p[i].y-=9.81*dt*dt;p[i].z+=Math.sin(step*dt*5+i*.12)*dt*dt*3;old[i]=x}
  for(let k=0;k<5;k++){for(let i=0;i<COLS;i++)p[i].copy(rest[i]);for(const [i,j,len,stiff] of edges){const d=p[j].clone().sub(p[i]),l=d.length();if(l<1e-8)continue;d.multiplyScalar(stiff*(l-len)/l);p[j].addScaledVector(d,i<COLS?-1:-.5);if(i>=COLS)p[i].addScaledVector(d,.5)}
   for(let i=COLS;i<n;i++)if(capsuleProject(p[i],a,b,.18))contacts++;
  }
 }
 const axis=b.clone().sub(a);const clearance=Math.min(...p.slice(COLS).map(x=>x.distanceTo(a.clone().addScaledVector(axis,T.MathUtils.clamp(x.clone().sub(a).dot(axis)/axis.lengthSq(),0,1)))))-.18;
 return {points:p.map(x=>x.toArray()),contacts,clearance,maxError:Math.max(...edges.filter(e=>e[3]===1).map(([i,j,len])=>Math.abs(p[i].distanceTo(p[j])-len)))};
}
export function fabricGeometry(){const geo=new T.BufferGeometry(),uv=[],ids=[];geo.setAttribute('position',new T.BufferAttribute(new Float32Array(COLS*ROWS*3),3));for(let y=0;y<ROWS;y++)for(let x=0;x<COLS;x++){uv.push(x/(COLS-1),1-y/(ROWS-1));const i=y*COLS+x;if(x+1<COLS&&y+1<ROWS)ids.push(i,i+COLS,i+1,i+1,i+COLS,i+COLS+1)}geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(ids);return geo}