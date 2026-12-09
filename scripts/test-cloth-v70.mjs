import assert from "node:assert/strict";
import {clothAt,projectSphere} from "./cloth_v70.mjs";
const p=[0,0,0];assert.equal(projectSphere(p,[0,0,0],.2),true);assert.ok(Math.abs(Math.hypot(...p)-.2)<1e-8);
const a=clothAt(.8,[{center:[0,1.12,.02],radius:.24}]),b=clothAt(.8,[{center:[0,1.12,.02],radius:.24}]);
assert.deepEqual(a,b);assert.equal(a.points.length,63);assert.ok(a.maxStretch<1.2);assert.ok(a.collisions>0);assert.ok(a.points.every(x=>x.every(Number.isFinite)));assert.deepEqual(a.points.slice(0,7),clothAt(0).points.slice(0,7));console.log("CLOTH_V70_PASS",a.collisions,a.maxStretch);
