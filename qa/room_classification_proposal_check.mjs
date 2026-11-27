import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
import { transformWithOxc } from '../frontend/node_modules/vite/dist/node/index.js';

const base = new URL('../docs/proposals/room-classification/proposed-files/',import.meta.url);
for (const file of ['frontend/src/pages/MeasurementCalculator.jsx','frontend/src/pages/MasterServices.jsx']) {
  const source = await fs.readFile(new URL(file,base),'utf8');
  await transformWithOxc(source,file,{jsx:{runtime:'automatic'}});
  console.log(`${file}: proposed JSX compiles`);
}
const source = await fs.readFile(new URL('frontend/src/utils/roomClassification.js',base),'utf8');
const {roomCategory} = await import(`data:text/javascript;base64,${Buffer.from(source).toString('base64')}`);
const master = [{id:9,name:'Utility',painting_area:'INTERIOR'}];
assert.equal(roomCategory({id:1,room_type:9,painting_area:'EXTERIOR'},[],master),'EXTERIOR');
assert.equal(roomCategory({id:1,room_type:9,painting_area:'INTERIOR'},[],master),'INTERIOR');
assert.equal(roomCategory({id:1,room_type:9},[],master),'INTERIOR');
assert.equal(roomCategory({id:1},[{room:1,work_area:'EXTERIOR'}]),'EXTERIOR');
assert.equal(roomCategory({id:1},[{room:1,work_area:'EXTERIOR'},{room:1,work_area:'INTERIOR'}]),'OTHER');
assert.equal(roomCategory({id:1,painting_area:'OTHER'},[{room:1,work_area:'INTERIOR'}]),'OTHER');
assert.equal(roomCategory({id:1},[]),'OTHER');
console.log('7 checks pass: contractor overrides, master defaults, existing measured rooms, mixed and miscellaneous rooms. No database writes.');
