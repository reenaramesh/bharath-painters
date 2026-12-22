import { Fragment, useState } from 'react';
import { Pencil, Plus, Trash2 } from 'lucide-react';
import { QuotationLineItemPopup } from './QuotationLineItemPopup';
import QuotationGroupingToggle from './QuotationGroupingToggle.jsx';
import LineItemImageStrip from './LineItemImageStrip.jsx';
import { quotationTotals } from '../utils/quotationPricing.js';
import { quotationLineKey, quotationServiceDetails } from '../utils/quotationServiceDetails.js';
import { groupQuotationItems } from '../utils/quotationHeadingGroups.js';
import { isUnfinishedLumpSumItem } from '../utils/quotationItemValidation.js';
import './quotation-work-item-summary.css';

const money = value => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(value);

export default function QuotationWorkItemSummary({ items, masters, onEdit, onDelete, onAdd, form, onLineChange, canEdit = true }) {
  const [groupBy, setGroupBy] = useState(
    String(form?.group_by_mode || 'trade').toLowerCase() === 'area' ? 'area' : 'trade',
  );
  const committed = items.filter(item => !isUnfinishedLumpSumItem(item, masters));
  const totals = quotationTotals(committed, form);
  const headingGroups = groupQuotationItems(committed, masters, form, groupBy);
  const [selection, setSelection] = useState(null);
  const selectedIndex = selection?.count === committed.length ? committed.findIndex((item, index) => quotationLineKey(item, index) === selection.key) : -1;
  const item = committed[selectedIndex];
  const values = item ? quotationServiceDetails(item, masters) : null;
  const lineMode = form && ['LINE', 'BOTH'].includes(form.discount_mode);
  const roomName = entry => entry.area_tag || entry.specification_details?.area_tag || entry.room_name || masters.rooms?.find(room => String(room.id) === String(entry.property_room_id || entry.room))?.name || entry.included_areas?.join(', ') || 'General';
  return <div className="lsq-work-items">
    <div className="lsq-toolbar"><h2 className="bp-ui-section-heading">Added Work Items ({committed.length})</h2><div className="flex flex-wrap items-center gap-2">{committed.length > 1 && <QuotationGroupingToggle mode={groupBy} onChange={setGroupBy} compact />}<button className="bp-ui-action" type="button" disabled={!canEdit} onClick={onAdd}><Plus size={16} aria-hidden="true" />Full Paint Details</button></div></div>
    {items.some(entry => isUnfinishedLumpSumItem(entry, masters)) && <p role="status" className="lsq-pending">Unfinished item retained. Tap Full Paint Details to continue editing it.</p>}
    <div className="lsq-desktop-table" role="region" aria-label="Added work items table" tabIndex={0}>
      <table data-mobile-table="keep"><colgroup>{[4,14,16,28,7,7,9,9,10].map((width,index)=><col key={index} style={{width:`${width}%`}} />)}</colgroup><thead><tr>{['#','Category','Room','Work & Material','Qty','Unit','Rate','Amount','Actions'].map(label=><th key={label} scope="col" data-no-sort="true">{label}</th>)}</tr></thead><tbody>{headingGroups.map((group) => <Fragment key={group.heading}>
        <tr className="lsq-heading-group-row"><th colSpan={9} scope="colgroup"><div className="lsq-heading-banner"><span>{group.heading}</span><small>{group.entries.length} {group.entries.length === 1 ? 'item' : 'items'} · {money(group.subtotal)}</small></div></th></tr>
        {group.entries.map(({ item: entry, index, line })=>{
          const details=quotationServiceDetails(entry,masters);
          const complete=entry.rate !== '' && entry.rate != null && Number.isFinite(Number(entry.rate)) && Number(entry.quantity)>0;
          const titleText=entry.description || details.product || details.service || 'Work item';
          const metaParts=[details.product && details.product !== titleText ? details.product : null, details.brand ? `Brand: ${details.brand}` : null, entry.coats > 1 ? `${entry.coats} coats` : null].filter(Boolean);
          return <tr key={quotationLineKey(entry,index)}><td>{index+1}</td><td>{details.category || group.heading}</td><td><span>{roomName(entry)}</span>{details.surface && <small>{details.surface}</small>}</td><td><p><strong>{titleText}</strong></p>{metaParts.length > 0 && <small>{metaParts.join(' · ')}</small>}{entry.calculation_method==='LUMPSUM' && <small>Fixed lump-sum</small>}{(entry.images || []).length > 0 && <div className="mt-1.5"><LineItemImageStrip images={entry.images} compact itemLabel={titleText} /></div>}</td><td>{line.quantity}</td><td>{details.unit || 'Job'}</td><td>{entry.rate !== '' && entry.rate != null ? money(Number(entry.rate)) : '—'}</td><td>{complete ? money(line.amount) : '—'}{form && line.discount > 0 && <small>Net {money(line.net)}</small>}</td><td><div className="lsq-actions"><button className="bp-ui-icon-action" type="button" disabled={!canEdit} aria-label={`Edit work item ${index+1}`} title="Edit" onClick={()=>onEdit(entry)}><Pencil size={16} aria-hidden="true" /></button><button className="lsq-delete bp-ui-icon-action" type="button" disabled={!canEdit} aria-label={`Delete work item ${index+1}`} title="Delete" onClick={()=>onDelete(entry)}><Trash2 size={16} aria-hidden="true" /></button></div></td></tr>;
        })}
      </Fragment>)}</tbody></table>
    </div>
    <div className="lsq-mobile-groups">{headingGroups.map((group) => <section key={group.heading} className="lsq-mobile-group" aria-label={group.heading}>
      <header className="lsq-mobile-group-header"><h3>{group.heading}</h3><span>{group.entries.length} {group.entries.length === 1 ? 'item' : 'items'} · {money(group.subtotal)}</span></header>
      <ul className="lsq-card-list" aria-label={`${group.heading} work items`}>{group.entries.map(({ item: entry, index, line }) => {
        const details = quotationServiceDetails(entry, masters);
        const complete = entry.rate !== '' && entry.rate != null && Number.isFinite(Number(entry.rate)) && Number(entry.quantity) > 0;
        const titleText = entry.description || details.product || details.service || 'Work item';
        const extras = [details.surface, details.brand ? `Brand: ${details.brand}` : null, entry.coats > 1 ? `${entry.coats} coats` : null].filter(Boolean);
        return <li key={quotationLineKey(entry, index)} className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm">
          <div className="flex items-start justify-between gap-2">
            <button type="button" className="block min-w-0 flex-1 text-left bp-ui-action" aria-label={`Open work item ${index + 1}`} aria-haspopup="dialog" onClick={() => setSelection({ key: quotationLineKey(entry, index), count: committed.length })}>
              <span className="block text-sm font-extrabold leading-snug text-slate-900">{index + 1}. {titleText}</span>
              <span className="mt-1.5 flex flex-wrap gap-1.5 text-xs text-slate-600">
                <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 font-semibold text-slate-700">{roomName(entry)}</span>
                {extras.map((extra) => <span key={extra} className="inline-block rounded-md bg-slate-100 px-2 py-0.5">{extra}</span>)}
              </span>
            </button>
            <div className="flex shrink-0 items-center gap-1.5">
              <button type="button" disabled={!canEdit} aria-label={`Edit work item ${index + 1}`} onClick={() => onEdit(entry)} className="grid h-11 w-11 shrink-0 place-items-center rounded-lg border border-slate-200 bg-white text-slate-700 hover:border-[#EA580C] hover:text-[#EA580C] disabled:opacity-40 bp-ui-icon-action"><Pencil size={16} aria-hidden="true" /></button>
              <button type="button" disabled={!canEdit} aria-label={`Delete work item ${index + 1}`} onClick={() => onDelete(entry)} className="grid h-11 w-11 shrink-0 place-items-center rounded-lg border border-red-200 bg-white text-red-600 hover:bg-red-50 disabled:opacity-40 bp-ui-icon-action"><Trash2 size={16} aria-hidden="true" /></button>
            </div>
          </div>
          <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2.5 text-xs">
            <span className="text-slate-600 tabular-nums">{line.quantity} {details.unit || 'Job'} × {entry.rate !== '' && entry.rate != null ? money(Number(entry.rate)) : 'Rate needed'}</span>
            <strong className="text-sm font-extrabold text-slate-950 tabular-nums">{complete ? money(line.amount) : '—'}</strong>
          </div>
          {(entry.images || []).length > 0 && (
            <div className="mt-2 pt-2 border-t border-slate-100">
              <LineItemImageStrip images={entry.images} compact itemLabel={titleText} />
            </div>
          )}
          {form && line.discount > 0 && <span className="mt-1 block text-right text-xs text-slate-500">Discount {money(line.discount)} · Net {money(line.net)}</span>}
        </li>;
      })}</ul>
    </section>)}</div>
    {!committed.length && <p className="lsq-empty">No work items added yet. Tap a work option above or enter your price to begin.</p>}
    <div className="lsq-subtotal"><span>Subtotal</span><output>{money(totals.subtotal)}</output></div>
    {!form && <p className="lsq-total-note">Discounts &amp; GST are applied in Step 3.</p>}
    {item && <QuotationLineItemPopup index={selectedIndex} description={item.description} editable={Boolean(form)} onClose={() => setSelection(null)}>
      <dl className="lsq-details">{[
        ['Work Category', values.category || values.service],
        ['Room / Area', roomName(item)],
        ['Surface', values.surface || 'Whole room / General'],
        ['Paint / Product', values.product || values.service],
        ['Work Description', item.description],
        ['Brand', values.brand],
        ['Quantity', totals.lines[selectedIndex].quantity],
        ['Unit', values.unit || 'Job'],
        ['No. of Coats', item.coats],
        ['Rate', money(Number(item.rate))],
        ['Item Amount', money(totals.lines[selectedIndex].amount)],
      ].filter(([, value]) => value != null && value !== '').map(([label, value]) => <div key={label} className={label === 'Work Description' ? 'lsq-detail-wide' : ''}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
      {item.calculation_method === 'LUMPSUM' && <p className="lsq-total-note">This saved item uses a fixed lump-sum amount. Its existing calculation is preserved.</p>}
      {form && <div className="lsq-line-discount"><label>Line discount<div className="qp-discount"><select className="bp-ui-control" aria-label={`Line ${selectedIndex + 1} discount type`} disabled={!canEdit || !lineMode} value={item.discount_type || 'FIXED'} onChange={event => onLineChange(item, 'discount_type', event.target.value)}><option value="PERCENTAGE">%</option><option value="FIXED">₹</option></select><input className="bp-ui-control" aria-label={`Line ${selectedIndex + 1} discount`} disabled={!canEdit || !lineMode} type="number" min="0" max={item.discount_type === 'PERCENTAGE' ? 100 : undefined} step="0.01" value={item.discount_value ?? 0} onChange={event => onLineChange(item, 'discount_value', event.target.value)} /></div></label><p>Net amount <output>{money(totals.lines[selectedIndex].net)}</output></p>{!lineMode && <p className="lsq-total-note">Line discounts are retained but inactive in overall-only mode.</p>}</div>}
      <div className="lsq-actions"><button className="bp-ui-action" type="button" disabled={!canEdit} aria-label={`Edit work item ${selectedIndex + 1}`} onClick={() => { setSelection(null); onEdit(item); }}><Pencil size={16} aria-hidden="true" />Edit</button><button type="button" disabled={!canEdit} className="lsq-delete bp-ui-action" aria-label={`Delete work item ${selectedIndex + 1}`} onClick={async () => { if (await onDelete(item)) setSelection(null); }}><Trash2 size={16} aria-hidden="true" />Delete</button></div>
    </QuotationLineItemPopup>}
  </div>;
}
