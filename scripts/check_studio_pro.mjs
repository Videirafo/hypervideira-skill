// Run beside the reviewed local Three.js package and studio_3d_pro.mjs.
import * as T from "three";
import {buildStage} from "./studio_3d_pro.mjs";
import assert from "node:assert/strict";
let worst=0,drift=0;
const s=buildStage("studio"),initial=[];
for(let i=0;i<120;i++){
    s.sample(i/12,.2);
    for(let j=0;j<2;j++){
        const foot=s.legs[j].foot,center=foot.getWorldPosition(new T.Vector3());
        worst=Math.max(worst,Math.abs(center.y-.095*.52-.11));
        if(i===0)initial[j]=center;
        else drift=Math.max(drift,Math.hypot(center.x-initial[j].x,center.z-initial[j].z));
    }
}
assert(worst<.015);assert(drift<.025);
console.log(JSON.stringify({samples:240,max_ground_error:worst,max_horizontal_drift:drift,pass:true}));
