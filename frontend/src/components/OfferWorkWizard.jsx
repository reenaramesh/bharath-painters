import { cloneElement, useEffect, useId, useMemo, useRef, useState } from 'react';
import { X } from 'lucide-react';
import api from '../api/client';
import { confirmAction } from '../utils/confirmAction.js';
import useDraftUnsavedChanges from '../hooks/useDraftUnsavedChanges';
import WorkOrderPricingFields from './WorkOrderPricingFields';
import { initialWorkOrderMargins, workOrderMoney, workOrderPricingPayload } from '../utils/workOrderPricing';
import { apiErrorMessage, connectionCounterparty } from '../utils/subcontract';
import { categoryGroups, eligibleChoices, allocationItems, resetOfferSource } from '../utils/workOrderOfferWizard';
import './offer-work-wizard.css';

const control='w-full min-w-0 rounded-xl border border-slate-300 bg-white px-3 py-2.5';

async function allRows(path) {
 const rows=[];
 while(path){const {data}=await api.get(path);rows.push(...(Array.isArray(data)?data:data.results || []));if(!data.next)break;const next=new URL(data.next,location.origin);path=next.pathname.replace(/^\/api/,'')+next.search;}
 return rows;
}

export default function OfferWorkWizard({initialQuotation='',initialContractor='',onClose,onCreated,onRequestScope}) {
 const [catalog,setCatalog]=useState({customers:[],properties:[],quotations:[]}),[categories,setCategories]=useState([]),[connections,setConnections]=useState([]);
 const [source,setSource]=useState({customer:'',property:'',quotation:''}),[quote,setQuote]=useState(null),[search,setSearch]=useState('');
 const [step,setStep]=useState(initialQuotation?2:1);
 const [mode,setMode]=useState('SINGLE'),[vendors,setVendors]=useState(['']),[allocation,setAllocation]=useState({}),[pricing,setPricing]=useState({});
 const [metadata,setMetadata]=useState({project_title:'Contractor work',terms:'',instructions:'',agreed_scope_summary:'',required_start_date:'',required_end_date:''});
 const [loading,setLoading]=useState(true),[quoteLoading,setQuoteLoading]=useState(false),[error,setError]=useState(''),[saving,setSaving]=useState(false),[review,setReview]=useState({}),[reviewKey,setReviewKey]=useState(''),[saved,setSaved]=useState([]),[retry,setRetry]=useState(0);
 const dialogRef=useRef(null),busy=useRef(false),creationKey=useRef(crypto.randomUUID());
 const dirty=Boolean(source.customer || Object.keys(allocation).length) && !saved.length;
 const allowNavigation=useDraftUnsavedChanges(dirty);
 const vendorRows=connections.filter(row=>row.can_send_work_order!==false).map(connectionCounterparty);
 const choices=eligibleChoices(catalog,source);
 const items=useMemo(()=>quote?.items || [],[quote]);
 const selectedQuote=catalog.quotations.find(row=>String(row.id)===source.quotation);
 const reserved=new Set(selectedQuote?.allocated_item_ids || []);
 const assignedVendors=useMemo(()=>vendors.filter(Boolean),[vendors]);
 const updatePricing=(vendor,update)=>setPricing(current=>({...current,[vendor]:typeof update==='function'?update(current[vendor]):update}));

 useEffect(()=>{const opener=document.activeElement,dialog=dialogRef.current;dialog.showModal();return()=>{dialog.close();opener?.focus();};},[]);
 useEffect(()=>{
  let active=true;setLoading(true);setError('');
  Promise.all([api.get('/outsourcing/work-orders/offer-catalog/'),allRows('/quotations/service-categories/'),allRows('/quotations/contractor-connections/?status=CONNECTED')]).then(([response,master,contacts])=>{
   if(!active)return;setCatalog(response.data);setCategories(master);setConnections(contacts);
   const preset=response.data.quotations.find(row=>String(row.id)===String(initialQuotation));
   if(preset)setSource({customer:String(preset.customer),property:String(preset.property),quotation:String(preset.id)});
   const connected=contacts.map(connectionCounterparty).some(row=>String(row.id)===String(initialContractor));if(connected)setVendors([String(initialContractor)]);
  }).catch(err=>{if(active)setError(apiErrorMessage(err,'Connected customers and quotation choices could not be loaded.'));}).finally(()=>{if(active)setLoading(false);});
  return()=>{active=false;};
 },[initialQuotation,initialContractor,retry]);
 useEffect(()=>{
  let active=true;setQuote(null);setPricing({});setReview({});
  if(!source.quotation){setQuoteLoading(false);return()=>{active=false;};}
  setQuoteLoading(true);api.get(`/quotations/${source.quotation}/`).then(({data})=>{if(active){setQuote(data);setMetadata(current=>({...current,project_title:data.property_name || 'Contractor work'}));}}).catch(err=>{if(active)setError(apiErrorMessage(err,'Quotation could not be loaded.'));}).finally(()=>{if(active)setQuoteLoading(false);});
  return()=>{active=false;};
 },[source.quotation]);
 useEffect(()=>{
  if(!quote)return;
  setPricing(current=>Object.fromEntries(assignedVendors.map(vendor=>[vendor,current[vendor] || {...initialWorkOrderMargins(items,null,quote),allocation_mode:true}])));
 },[quote,items,assignedVendors]);
 const selectionReady=Boolean(source.customer && source.property && source.quotation && quote && !quoteLoading && vendors.every(Boolean) && new Set(vendors).size===vendors.length && assignedVendors.length && assignedVendors.every(vendor=>allocationItems(allocation,vendor).length>0 && pricing[vendor] && (pricing[vendor].gst_mode==='NO_GST' || Number(pricing[vendor].gst_percentage)>0)));
 const previewKey=JSON.stringify([source.quotation,allocation,pricing,vendors]);
 useEffect(()=>{
  let active=true;setReview({});setReviewKey('');
  if(!selectionReady)return()=>{active=false;};
  const timer=setTimeout(()=>{
   Promise.all(assignedVendors.map(async vendor=>{const ids=allocationItems(allocation,vendor);const {data}=await api.post('/outsourcing/work-orders/pricing-preview/',{quotation:quote.id,quotation_item_ids:ids,pricing_input:workOrderPricingPayload(items,ids,pricing[vendor])});return [vendor,data];})).then(rows=>{if(active){setReview(Object.fromEntries(rows));setReviewKey(previewKey);}}).catch(err=>{if(active)setError(apiErrorMessage(err,'Pricing could not be calculated. Check the margin and GST values.'));});
  },200);
  return()=>{active=false;clearTimeout(timer);};
 },[selectionReady,previewKey,quote,items,assignedVendors,allocation,pricing]);

 async function changeSource(field,value,control){
  if(value===source[field])return;
  if(Object.values(allocation).some(Boolean) || vendors.some(Boolean)){
   if(control)control.value=source[field];
   if(!await confirmAction({question:'Are you sure you want to discard the selected work and vendor allocations?',detail:`Changing the ${field} clears these selections.`}))return;
  }
  setSource(resetOfferSource(source,field,value));setAllocation({});setReview({});setPricing({});setVendors(['']);creationKey.current=crypto.randomUUID();setError('');
 }
 function replaceVendor(index,value){const previous=vendors[index];setVendors(current=>current.map((entry,i)=>i===index?value:entry));setAllocation(current=>Object.fromEntries(Object.entries(current).map(([id,vendor])=>[id,vendor===previous && previous ? '' : vendor])));}
 async function changeVendor(index,value,control){const previous=vendors[index];if(previous===value)return;if(previous && allocationItems(allocation,previous).length){if(control)control.value=previous;if(!await confirmAction({question:'Are you sure you want to discard this vendor’s allocations?',detail:vendorName(previous)}))return;}replaceVendor(index,value);}
 async function removeVendor(index){if(vendors[index] && !await confirmAction({question:'Are you sure you want to remove this vendor?',detail:vendorName(vendors[index])}))return;replaceVendor(index,'');setVendors(current=>current.filter((_,i)=>i!==index));}
 async function changeMode(value,control){if(mode===value)return;if(Object.values(allocation).some(Boolean) || vendors.some(Boolean)){if(control)control.value=mode;if(!await confirmAction({question:'Are you sure you want to discard the current vendor selections and allocations?',detail:'Changing assignment mode clears them.'}))return;}setMode(value);setVendors(['']);setAllocation({});}
 function assign(ids,vendor){setAllocation(current=>({...current,...Object.fromEntries(ids.filter(id=>!reserved.has(id)).map(id=>[id,vendor]))}));}
 async function close(){if(busy.current)return;if(dirty && !await confirmAction({question:'Are you sure you want to discard these Work Order selections?'}))return;if(busy.current)return;allowNavigation();onClose();}
 async function requestScope(){if(busy.current)return;if(dirty && !await confirmAction({question:'Are you sure you want to discard these Work Order selections?',detail:'The scope-offer form will open instead.'}))return;allowNavigation();onRequestScope();}
 const canSave=selectionReady && !loading && !saving && reviewKey===previewKey && assignedVendors.every(vendor=>review[vendor]);
 async function save(){
  if(busy.current || !canSave)return;
  busy.current=true;setSaving(true);setError('');
  try{
   const payload={customer:Number(source.customer),property:Number(source.property),quotation:Number(source.quotation),creation_key:creationKey.current,assignments:assignedVendors.map(vendor=>({...metadata,required_start_date:metadata.required_start_date || null,required_end_date:metadata.required_end_date || null,receiving_contractor:Number(vendor),quotation_item_ids:allocationItems(allocation,vendor),pricing_input:workOrderPricingPayload(items,allocationItems(allocation,vendor),pricing[vendor])}))};
   const {data}=await api.post('/outsourcing/work-orders/allocation-drafts/',payload);allowNavigation();setSaved(data.work_orders);
   if(data.work_orders.length===1)onCreated(data.work_orders[0]);
  }catch(err){setError(apiErrorMessage(err,'Drafts could not be saved. Your selections are retained.'));}finally{busy.current=false;setSaving(false);}
 }
 const vendorName=vendor=>vendorRows.find(row=>String(row.id)===String(vendor))?.label || 'Partner';
 const step1Ready=Boolean(source.customer && source.property && source.quotation && quote && !quoteLoading);
 const step2Ready=Boolean(step1Ready && assignedVendors.length && assignedVendors.every(vendor=>allocationItems(allocation,vendor).length>0));
 const totalOffer=assignedVendors.reduce((sum,v)=>sum+Number(review[v]?.agreed_amount || 0),0);
 const wizardSteps=[
   [1,'1. Pick Site & Quote',true],
   [2,'2. Pick Partner & Work',step1Ready],
   [3,'3. Check Price & Save',step2Ready],
 ];
 return <dialog ref={dialogRef} data-popup-protection="handled" aria-labelledby="offer-wizard-title" onCancel={event=>{event.preventDefault();close();}} className="offer-work-wizard">
  <header className="flex items-start justify-between gap-3"><div><h2 id="offer-wizard-title" className="text-xl font-bold bp-ui-section-heading">Give work to a partner contractor</h2><p className="mt-1 text-xs text-slate-500">Follow 3 simple steps: choose the house quote, pick who will do the work, and check the offer price.</p></div><button type="button" onClick={close} disabled={saving} aria-label="Close work offer" className="grid min-h-11 min-w-11 place-items-center bp-ui-icon-action"><X size={20}/></button></header>
  {saved.length ? <section className="space-y-4"><p role="status" className="rounded-xl bg-emerald-50 p-3 font-semibold text-emerald-800">{saved.length} Work Order Draft{saved.length>1?'s':''} saved. Nothing has been shared yet — open to review &amp; send.</p>{saved.map(order=><a key={order.id} className="block min-h-11 rounded-xl border border-slate-200 bg-slate-50 p-3 font-semibold text-slate-900" href={`/subcontract-work-orders/${order.id}`}>{order.reference} · {order.receiving_contractor_name} · {workOrderMoney(order.agreed_amount)} · Open Draft →</a>)}<button type="button" className="min-h-11 rounded-xl border px-4 bp-ui-action" onClick={()=>onCreated()}>Close and view Work Orders</button></section> : <>
   <nav className="offer-step-bar" aria-label="Work offer steps">{wizardSteps.map(([num,label,enabled])=><button key={num} type="button" disabled={!enabled} onClick={()=>setStep(num)} className={`offer-step-pill ${step===num?'is-active':num<step?'is-done':''}`}>{label}</button>)}</nav>
   {loading && <p role="status">Loading your customers and approved quotes…</p>}
   {error && <div role="alert" className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}{loading===false && !catalog.customers.length && <button type="button" onClick={()=>setRetry(value=>value+1)} className="ml-2 min-h-11 underline bp-ui-action">Retry loading</button>}</div>}
   <fieldset disabled={loading || saving} className="min-w-0 space-y-4">
   {step===1 && <section className="offer-source-section"><h3 className="font-bold">Step 1: Which customer &amp; site work?</h3><div className="offer-source-grid"><Field label="Find customer (name or phone)"><input className={(control) + " bp-ui-control"} value={search} onChange={event=>setSearch(event.target.value)} placeholder="Type name or phone number"/></Field><Field label="Choose customer"><select className={(control) + " bp-ui-control"} value={source.customer} onChange={event=>changeSource('customer',event.target.value,event.currentTarget)}><option value="">Select customer</option>{catalog.customers.filter(row=>`${row.name} ${row.mobile}`.toLowerCase().includes(search.toLowerCase())).map(row=><option key={row.id} value={row.id}>{row.name} · {row.mobile}</option>)}</select></Field>{!catalog.customers.length && <p className="text-sm">No customers found yet.</p>}</div>
   <div className="offer-source-grid"><Field label="Choose site / house"><select disabled={!source.customer} className={(control) + " bp-ui-control"} value={source.property} onChange={event=>changeSource('property',event.target.value,event.currentTarget)}><option value="">Select site / house</option>{choices.properties.map(row=><option key={row.id} value={row.id}>{row.name} · {row.city}</option>)}</select></Field>{source.customer && !choices.properties.length && <p>No sites found for this customer.</p>}
   <Field label="Choose quote"><select disabled={!source.property} className={(control) + " bp-ui-control"} value={source.quotation} onChange={event=>changeSource('quotation',event.target.value,event.currentTarget)}><option value="">Select approved quote</option>{choices.quotations.map(row=><option key={row.id} value={row.id}>{row.quotation_number} · Rev {row.revision} · {workOrderMoney(row.amount)}</option>)}</select></Field>{selectedQuote && <dl className="offer-quote-summary"><dt>Quote status</dt><dd>{selectedQuote.status_display}</dd><dt>Quote date</dt><dd>{selectedQuote.date}</dd><dt>Your customer total</dt><dd>{workOrderMoney(selectedQuote.amount)}</dd></dl>}{quoteLoading && <p role="status">Loading work items from this quote…</p>}{source.property && !choices.quotations.length && <p>No approved quotes belong to this site yet.</p>}</div><button type="button" onClick={requestScope} className="min-h-11 text-left text-xs font-semibold text-indigo-700 underline bp-ui-action">Want to ask a partner for their rate without a customer quote? Use Scope Offer →</button></section>}

   {step===2 && quote && <>
    <section className="offer-section space-y-3"><h3 className="font-bold">Step 2A: Who will do this work?</h3><Field label="How many partners?"><select className={(control) + " bp-ui-control"} value={mode} onChange={event=>changeMode(event.target.value,event.currentTarget)}><option value="SINGLE">Give work to 1 partner contractor</option><option value="MULTIPLE">Split work between 2+ partner contractors</option></select></Field>{vendors.map((vendor,index)=><div key={index} className="flex min-w-0 items-end gap-2"><Field label={mode==='SINGLE'?'Choose partner contractor':`Partner ${index+1}`}><select className={(control) + " bp-ui-control"} value={vendor} onChange={event=>changeVendor(index,event.target.value,event.currentTarget)}><option value="">Select connected contractor</option>{vendorRows.filter(row=>String(row.id)===vendor || !vendors.includes(String(row.id))).map(row=><option key={row.id} value={row.id}>{row.label}</option>)}</select></Field>{mode==='MULTIPLE' && vendors.length>1 && <button type="button" className="min-h-11 rounded-lg border px-3 bp-ui-action" aria-label={`Remove partner ${index+1}`} onClick={()=>removeVendor(index)}>Remove</button>}</div>)}{mode==='MULTIPLE' && <button type="button" className="min-h-11 rounded-xl border px-4 bp-ui-action" onClick={()=>setVendors(current=>[...current,''])}>+ Add another partner</button>}</section>
    <section className="offer-section"><h3 className="font-bold">Step 2B: Tick the work items to give</h3><p className="text-sm text-slate-600">Select a whole trade above or tick individual lines below.</p>{categoryGroups(items,categories).map(group=>{const availableIds=group.items.filter(item=>!reserved.has(item.id)).map(item=>item.id);const allPicked=mode==='SINGLE' && Boolean(vendors[0]) && availableIds.length>0 && availableIds.every(id=>allocation[id]===vendors[0]);return <section key={group.key} className="offer-category"><div className="flex flex-wrap items-center justify-between gap-2"><h4 className="font-bold text-slate-900">{group.name} ({group.items.length})</h4>{mode==='SINGLE' ? <button type="button" disabled={!vendors[0] || !availableIds.length} onClick={()=>assign(availableIds,allPicked?'':vendors[0])} className="min-h-10 rounded-lg border border-indigo-200 bg-indigo-50 px-3 text-xs font-bold text-indigo-700 disabled:opacity-40">{allPicked?'Unselect all '+group.name:'Select all '+group.name}</button> : <select aria-label={`Assign ${group.name} category`} className={(control) + " bp-ui-control max-w-xs"} value="" onChange={event=>assign(group.items.map(item=>item.id),event.target.value)}><option value="">Assign whole trade to…</option>{assignedVendors.map(vendor=><option key={vendor} value={vendor}>{vendorName(vendor)}</option>)}</select>}</div>{group.items.map(item=><div key={item.id} className="offer-item"><div><strong>{item.description}</strong><small>{item.quantity} {item.unit_name} · Your quote rate {workOrderMoney(item.rate)}</small></div>{reserved.has(item.id) ? <span className="text-sm text-slate-500">Already given out</span> : mode==='SINGLE' ? <label className="flex min-h-11 items-center gap-2 font-semibold"><input type="checkbox" aria-label={`Allocate ${item.description}`} disabled={!vendors[0]} checked={Boolean(vendors[0]) && allocation[item.id]===vendors[0]} onChange={event=>assign([item.id],event.target.checked?vendors[0]:'')}/>Include</label> : <select aria-label={`Assign ${item.description}`} className={(control) + " bp-ui-control"} value={allocation[item.id] || ''} onChange={event=>assign([item.id],event.target.value)}><option value="">Not assigned</option>{assignedVendors.map(vendor=><option key={vendor} value={vendor}>{vendorName(vendor)}</option>)}</select>}</div>)}</section>;})}<p role="status" className="text-xs font-semibold text-slate-600">{items.filter(item=>!reserved.has(item.id) && !allocation[item.id]).length} items left unselected.</p></section>
    <div className="offer-source-grid"><Field label="Work start date (optional)"><input className={(control) + " bp-ui-control"} type="date" value={metadata.required_start_date} onChange={event=>setMetadata(current=>({...current,required_start_date:event.target.value}))}/></Field><Field label="Work finish date (optional)"><input className={(control) + " bp-ui-control"} type="date" value={metadata.required_end_date} onChange={event=>setMetadata(current=>({...current,required_end_date:event.target.value}))}/></Field></div>
   </>}

   {step===3 && quote && <>
    <section className="offer-section space-y-3"><h3 className="font-bold">Step 3: Check offer price &amp; notes</h3>{selectedQuote && <div className="offer-price-compare"><div><span>Your Customer Quote</span><strong>{workOrderMoney(selectedQuote.amount)}</strong></div><div><span>Partner Offer Total</span><strong>{totalOffer ? workOrderMoney(totalOffer) : 'Calculating…'}</strong></div></div>}{assignedVendors.filter(vendor=>allocationItems(allocation,vendor).length>0).map(vendor=><details key={vendor} open className="rounded-xl border border-slate-200 p-3"><summary className="min-h-10 cursor-pointer font-bold text-slate-900">{vendorName(vendor)} — {allocationItems(allocation,vendor).length} items {review[vendor]?.agreed_amount ? `(${workOrderMoney(review[vendor].agreed_amount)})` : ''}</summary><div className="mt-3">{pricing[vendor] && <WorkOrderPricingFields items={items} selected={allocationItems(allocation,vendor)} pricing={pricing[vendor]} onChange={update=>updatePricing(vendor,update)} showTax/>}</div></details>)}
    <details><summary className="min-h-11 cursor-pointer font-semibold">Optional title, notes &amp; terms</summary><div className="mt-2 space-y-3">{[['project_title','Work title'],['agreed_scope_summary','Short scope summary'],['instructions','Site instructions for partner'],['terms','Payment or work terms']].map(([key,label])=><Field key={key} label={label}>{key==='project_title' ? <input className={(control) + " bp-ui-control"} maxLength={200} value={metadata[key]} onChange={event=>setMetadata(current=>({...current,[key]:event.target.value}))}/> : <textarea className={(control) + " bp-ui-control"} rows={2} value={metadata[key]} onChange={event=>setMetadata(current=>({...current,[key]:event.target.value}))}/>}</Field>)}</div></details></section>
   </>}
   </fieldset>
   {step===3 && selectionReady && reviewKey===previewKey && <p role="status" className="text-sm font-semibold text-emerald-700">Price calculated cleanly. Saving creates a Draft only — you can review it before sending.</p>}
   <footer className="offer-step-actions">
     <div className="flex gap-2">
       <button type="button" disabled={saving} onClick={close} className="min-h-11 rounded-xl border px-4 bp-ui-action">Cancel</button>
       {step>1 && <button type="button" disabled={saving} onClick={()=>setStep(s=>Math.max(1,s-1))} className="min-h-11 rounded-xl border px-4 font-semibold bp-ui-action">← Back</button>}
     </div>
     {step===1 && <button type="button" disabled={!step1Ready} onClick={()=>setStep(2)} className="min-h-11 rounded-xl bg-[#5740ec] px-5 font-bold text-white disabled:opacity-40 bp-ui-action">Next: Pick Partner &amp; Work →</button>}
     {step===2 && <button type="button" disabled={!step2Ready} onClick={()=>setStep(3)} className="min-h-11 rounded-xl bg-[#5740ec] px-5 font-bold text-white disabled:opacity-40 bp-ui-action">Next: Check Price &amp; Save →</button>}
     {step===3 && <button type="button" disabled={!canSave} onClick={save} className="min-h-11 rounded-xl bg-[#5740ec] px-5 font-bold text-white disabled:opacity-50 bp-ui-action">{saving?'Saving\u2026':assignedVendors.length>1?'Save Work Order Drafts':'Save Work Order Draft'}</button>}
   </footer>
  </>}
 </dialog>;
}

function Field({label,children}){const id=useId();return <div className="block min-w-0 flex-1"><label htmlFor={id} className="mb-2 block text-sm font-semibold">{label}</label>{cloneElement(children,{id})}</div>;}
