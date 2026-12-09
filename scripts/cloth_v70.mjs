// Deterministic bounded Verlet cloth with fixed edge, stretch constraints and sphere collision.
export function projectSphere(p,center,r){
 const dx=p[0]-center[0],dy=p[1]-center[1],dz=p[2]-center[2],d=Math.hypot(dx,dy,dz);
 if(d>=r)return false;
 const k=d>1e-8?r/d:0;
 p[0]=center[0]+(d>1e-8?dx*k:0);p[1]=center[1]+(d>1e-8?dy*k:r);p[2]=center[2]+(d>1e-8?dz*k:0);return true;
}
export function clothAt(t,colliders=[]){
 if(!Number.isFinite(t)||t<0||t>60)throw Error("invalid time");
 const cols=7,rows=9,dx=.026,dy=.036,points=[],prev=[],edges=[];
 for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){const p=[-.15+(i-3)*dx,1.43-j*dy,.226];points.push(p);prev.push(p.slice())}
 const add=(a,b,len)=>edges.push([a,b,len]);
 for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){const a=j*cols+i;if(i+1<cols)add(a,a+1,dx);if(j+1<rows)add(a,a+cols,dy);if(i+1<cols&&j+1<rows)add(a,a+cols+1,Math.hypot(dx,dy))}
 const steps=Math.floor((t%5)*60),dt=1/60;let collisions=0;
 for(let k=0;k<steps;k++){
  for(let i=cols;i<points.length;i++){
   const p=points[i],q=prev[i],v=p.map((x,j)=>(x-q[j])*.97);prev[i]=p.slice();
   p[0]+=v[0]+.18*Math.sin(k*.15+i*.3)*dt*dt;p[1]+=v[1]-9.81*dt*dt;p[2]+=v[2]+.3*Math.sin(k*.1)*dt*dt;
  }
  for(let pass=0;pass<7;pass++){
   for(const [a,b,rest] of edges){
    const p=points[a],q=points[b],d=Math.hypot(q[0]-p[0],q[1]-p[1],q[2]-p[2]);if(d<1e-8)continue;
    const wa=a<cols?0:1,wb=b<cols?0:1;if(!wa&&!wb)continue;
    const f=(d-rest)/d/(wa+wb);for(let n=0;n<3;n++){const v=(q[n]-p[n])*f;p[n]+=v*wa;q[n]-=v*wb}
   }
   for(let i=cols;i<points.length;i++)for(const x of colliders)if(projectSphere(points[i],x.center,x.radius))collisions++;
  }
 }
 let maxStretch=0;for(const [a,b,rest] of edges)maxStretch=Math.max(maxStretch,Math.hypot(...points[b].map((x,i)=>x-points[a][i]))/rest);
 return {points,cols,rows,collisions,maxStretch};
}
