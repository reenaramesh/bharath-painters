import fs from 'node:fs';
import { saveGroup, assignmentQuotationItems } from '../frontend/src/utils/groupedQuotation.js';
import { masters } from '../frontend/src/preview/quotationGrouping/fixtures.js';
const measurement = { id:7, version:2, rooms:[{id:1,name:'Bedroom'},{id:null,name:'Exterior'}], surfaces:[
  {id:11,room:1,work_area:'INTERIOR',surface_type:'WALL',name:'Normal Walls',net_area:330},
  {id:12,room:1,work_area:'EXTERIOR',surface_type:'WALL',name:'Exterior Walls',net_area:40},
  {id:13,room:1,work_area:'INTERIOR',surface_type:'OTHER',area_group_name:'Texture Walls',net_area:110},
  {id:14,room:null,work_area:'EXTERIOR',surface_type:'WALL',name:'Legacy Exterior',net_area:100},
] };
let state = {groups:[],specials:[],services:[],rates:{}};
for (const [id,work_area,surface,room_ids] of [['inside','INTERIOR','WALL',[1]],['outside','EXTERIOR','WALL',[1,null]],['texture','INTERIOR','OTHER:Texture Walls',[1]]]) {
  state = saveGroup(state,{id,name:`${work_area} ${surface}`,work_area,measurement_record:7,painting_item:true,surface,room_ids,spec:{service_category:1,paint_type:1,coats:2,primer_coats:1,painting_process:'PRIMER_PAINT'}},measurement,masters);
  state.rates[id] = 20;
}
fs.mkdirSync('qa/painting-items',{recursive:true});
fs.writeFileSync('qa/painting-items/payload.json',JSON.stringify({measurement,items:assignmentQuotationItems(measurement,state,masters)},null,2));
