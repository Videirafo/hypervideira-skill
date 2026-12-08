// Run beside the reviewed Three.js package and generated GLB.
import * as T from "three";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";
import {readFile} from "node:fs/promises";
import assert from "node:assert/strict";
const b=await readFile(process.argv[2]);const g=await new GLTFLoader().parseAsync(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),"");
const sk=[],m=[];g.scene.traverse(o=>{if(o.isSkinnedMesh)sk.push(o);if(o.morphTargetInfluences?.length)m.push(o)});
assert.equal(sk.length,4);assert.equal(m.length,1);assert.equal(m[0].morphTargetInfluences.length,3);assert.equal(g.animations.length,1);
const s=sk[0],i=Math.floor(s.geometry.attributes.position.count*.7),v=new T.Vector3();g.scene.updateMatrixWorld(true);s.skeleton.update();s.getVertexPosition(i,v);const before=v.clone();
const mixer=new T.AnimationMixer(g.scene);mixer.clipAction(g.animations[0]).play();mixer.update(.7);g.scene.updateMatrixWorld(true);s.skeleton.update();s.getVertexPosition(i,v);assert(v.distanceTo(before)>1e-5);
console.log(JSON.stringify({skinned_meshes:sk.length,morph_meshes:m.length,animations:g.animations.length,vertex_displacement:v.distanceTo(before),import_pass:true}));
