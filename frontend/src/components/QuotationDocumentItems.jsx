import { Fragment, useState } from 'react';
import { Eye } from 'lucide-react';
import { quotationItemHeaders, quotationItemPresentation } from '../utils/quotationItemPresentation.js';
import { quotationTotals } from '../utils/quotationPricing.js';
import { groupQuotationItems } from '../utils/quotationHeadingGroups.js';
import QuotationGroupingToggle from './QuotationGroupingToggle.jsx';
import LineItemImageStrip from './LineItemImageStrip.jsx';
import './quotation-document-items.css';

const money = value => new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR'}).format(Number(value || 0));

function itemBadges(item, included) {
  const tags = [];
  if (item?.is_optional) {
    tags.push({
      label: included ? 'Optional · Included' : 'Optional · Excluded',
      tone: included ? 'qdi-pill-optional' : 'qdi-pill-excluded',
    });
  }
  const paidBy = String(item?.paid_by || 'OWNER').toUpperCase();
  if (paidBy === 'TENANT') tags.push({ label: 'Tenant', tone: 'qdi-pill-tenant' });
  else if (paidBy === 'SHARED') tags.push({ label: '50/50 Split', tone: 'qdi-pill-shared' });
  return tags;
}

export function QuotationDocumentItemDetails({item,masters,rooms,form}) {
  const values=quotationItemPresentation(item,masters,rooms);
  const line=quotationTotals([item],form).lines[0];
  const areaLabel = item.area_tag || item.specification_details?.area_tag || values.roomSurface;
  const paidLabel = String(item?.paid_by || 'OWNER').toUpperCase() === 'TENANT'
    ? 'Tenant'
    : String(item?.paid_by || 'OWNER').toUpperCase() === 'SHARED'
      ? 'Shared 50/50'
      : 'Owner';
  const unitLabel = item.unit_name || item.custom_unit || (typeof item.unit === 'string' && !/^\d+$/.test(item.unit) ? item.unit : masters?.units?.find(unit => String(unit.id) === String(item.unit))?.name) || 'Job';
  const showCoats = !item?.is_additional_service && String(values.category || '').toLowerCase().includes('paint');
  const fields=[
    ['Service / Product Category',values.category],
    ['Room / Area & Surface',areaLabel],
    ['Description',values.description],
    ['Brand / Product',values.brandProduct],
    ['Coats', showCoats ? values.coats : '—'],
    ['Quantity', `${line.quantity} ${unitLabel}`],
    ['Unit', unitLabel],
    ['Rate',money(item.rate)],
    ['Allocation', item?.is_optional ? `Optional (${paidLabel})` : `Must-Do (${paidLabel})`],
    ...(line.discount > 0 ? [['Gross amount',money(line.amount)],['Line discount',money(line.discount)]] : []),
    ['Total',money(line.net)],
  ];
  return (
    <div className="space-y-3">
      <dl className="quotation-document-detail-grid">{fields.map(([label,value])=><div key={label} className={['Service / Product Category','Room / Area & Surface','Description','Brand / Product','Total'].includes(label)?'is-wide':''}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
      {(item.images || []).length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
          <p className="mb-2 text-xs font-bold uppercase tracking-wide text-slate-500">Inspection Photos</p>
          <LineItemImageStrip images={item.images} itemLabel={values.description} />
        </div>
      )}
    </div>
  );
}

export default function QuotationDocumentItems({
  items,
  masters,
  rooms,
  form,
  onView,
  columnWidths,
  tableRef,
  renderResizer,
  mobileOnly = false,
  groupBy,
  onGroupByChange,
  showGroupToggle = false,
  optionalSelectable = false,
  selectedOptionalIds = null,
  onToggleOptional,
}) {
  const [internalGroupBy, setInternalGroupBy] = useState(
    String(form?.group_by_mode || 'trade').toLowerCase() === 'area' ? 'area' : 'trade',
  );
  const activeGroupBy = groupBy ?? internalGroupBy;
  const handleGroupByChange = onGroupByChange ?? setInternalGroupBy;

  const effectiveItems = optionalSelectable && Array.isArray(selectedOptionalIds)
    ? items.map((item) =>
        item.is_optional ? { ...item, customer_selected: selectedOptionalIds.includes(item.id) } : item,
      )
    : items;

  const totals = quotationTotals(effectiveItems, form);
  const headingGroups = groupQuotationItems(effectiveItems, masters, form, activeGroupBy);
  const headers = onView ? quotationItemHeaders : quotationItemHeaders.slice(0, -1);
  const widths = columnWidths || (onView ? [14,15,15,13,6,8,8,12,9] : [16,17,17,15,6,9,9,11]);

  const rows = effectiveItems.map((item, index) => {
    const values = quotationItemPresentation(item, masters, rooms);
    const unit = item.unit_name || item.custom_unit || (typeof item.unit === 'string' && !/^\d+$/.test(item.unit) ? item.unit : masters?.units?.find(entry => String(entry.id) === String(item.unit))?.name) || 'Sq ft';
    const included = totals.lines[index].included !== false;
    const areaText = item.area_tag || item.specification_details?.area_tag || values.roomSurface;
    const badges = itemBadges(item, included);
    const isPaintingRow = !item?.is_additional_service && String(values.category || '').toLowerCase().includes('paint');
    return {
      item,
      index,
      values,
      unit,
      included,
      badges,
      areaText,
      cells: [
        values.category,
        areaText,
        values.description,
        values.brandProduct,
        isPaintingRow ? values.coats : '—',
        totals.lines[index].quantity,
        money(item.rate),
        included ? money(totals.lines[index].net) : `(${money(totals.lines[index].net)})`,
      ],
    };
  });

  return <>
    {showGroupToggle && (
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 pt-3 pb-1">
        <span className="text-xs font-semibold text-slate-500">
          View grouped {activeGroupBy === 'area' ? 'by room / flat area' : 'by trade heading'}
        </span>
        <QuotationGroupingToggle mode={activeGroupBy} onChange={handleGroupByChange} compact />
      </div>
    )}
    <div className="quotation-document-mobile">{headingGroups.map((group) => <section key={group.heading} className="quotation-document-mobile-group" aria-label={group.heading}>
      <header className="quotation-document-mobile-group-header" data-trade={group.heading.toLowerCase()}><h3>{group.heading}</h3><span>{group.entries.length} {group.entries.length === 1 ? 'item' : 'items'} · {money(group.netTotal)}</span></header>
      <div className="quotation-document-mobile-list">{group.entries.map(({ index }) => {
        const { item, cells, values, unit, included, badges, areaText } = rows[index];
        return <article className={`${onView ? 'quotation-document-box' : ''} ${!included ? 'opacity-60' : ''}`} key={item.id || item.field_id || index}>
          {optionalSelectable && item.is_optional && (
            <label className="qdi-optional-toggle">
              <span className="inline-flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={included}
                  onChange={() => onToggleOptional?.(item.id)}
                />
                <span>{included ? 'Included Optional Add-on' : 'Optional Add-on (Excluded)'}</span>
              </span>
              <span className="tabular-nums font-bold text-indigo-700">{included ? cells[7] : `+${money(totals.lines[index].net)}`}</span>
            </label>
          )}
          {onView ? <button className="quotation-document-card" type="button" aria-label={`View work item ${index+1}`} aria-haspopup="dialog" onClick={()=>onView(item,index)}>
          <span className="quotation-document-card-heading">
            <span className="quotation-document-card-header"><span>Item {index+1} · {cells[0]}</span><strong>{cells[7]}</strong></span>
            <span className="quotation-document-card-scope">{item.area_tag || values.surfaceRoom}</span>
            <span className="quotation-document-card-product">{values.product}{badges.length ? ` · ${badges.map((b) => b.label).join(' · ')}` : ''}</span>
          </span>
          <span className="quotation-document-card-metrics">{[["Quantity",`${Number(cells[5]).toLocaleString('en-IN',{maximumFractionDigits:2})} ${unit}`],["Rate",cells[6]],["Amount",cells[7]]].map(([label,value])=><span key={label}><small>{label}</small><b>{value}</b></span>)}</span>
          {(item.images || []).length > 0 && (
            <span className="mt-1.5 inline-block rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-bold text-indigo-700">
              {item.images.length} inspection photo{item.images.length === 1 ? '' : 's'}
            </span>
          )}
        </button> : <div className="qdi-preview-card">
          <div className="qdi-preview-top">
            <div className="qdi-preview-main">
              <div className="qdi-preview-pills">
                <span className="qdi-preview-num">{index+1}.</span>
                {areaText && <span className="qdi-preview-room">{areaText}</span>}
                {cells[0] && <span className="qdi-preview-cat">{cells[0]}</span>}
              </div>
              <p className={`qdi-preview-desc ${!included ? 'line-through text-slate-500' : ''}`}>{cells[2] || cells[0]}</p>
              {((cells[3] && cells[3] !== '—') || (cells[4] != null && cells[4] !== '—' && cells[4] !== '')) && (
                <p className="qdi-preview-sub">
                  {[cells[3] && cells[3] !== '—' ? cells[3] : '', cells[4] != null && cells[4] !== '—' && cells[4] !== '' ? `${cells[4]} coat${String(cells[4]) === '1' ? '' : 's'}` : ''].filter(Boolean).join(' · ')}
                </p>
              )}
              {badges.length > 0 && (
                <div className="qdi-badge-row">
                  {badges.map((badge) => (
                    <span key={badge.label} className={`qdi-pill ${badge.tone}`}>{badge.label}</span>
                  ))}
                </div>
              )}
              {(item.images || []).length > 0 && (
                <div className="mt-2">
                  <LineItemImageStrip images={item.images} compact itemLabel={cells[2] || cells[0]} />
                </div>
              )}
            </div>
            <strong className={`qdi-preview-total ${!included ? 'line-through text-slate-400' : ''}`}>{cells[7]}</strong>
          </div>
          <div className="qdi-preview-metrics">
            <span><small>{unit || 'Qty'}</small><b>{Number(cells[5]).toLocaleString('en-IN',{maximumFractionDigits:2})}</b></span>
            <span><small>Rate</small><b>{cells[6]}</b></span>
            <span><small>Total</small><b>{cells[7]}</b></span>
          </div>
        </div>}</article>;
      })}</div>
    </section>)}</div>
    {!mobileOnly && <div className="quotation-document-region" role="region" aria-label="Quotation item details" tabIndex={0}><table ref={tableRef} className="quotation-document-table" data-mobile-table="keep">
      <colgroup>{widths.map((width,index)=><col key={index} style={{width:`${width}%`}} />)}</colgroup>
      <thead><tr>{headers.map((label,index)=><th key={label} scope="col" className="quotation-resizable-heading">{label}{renderResizer?.(index)}</th>)}</tr></thead>
      <tbody>{headingGroups.map((group) => <Fragment key={group.heading}>
        <tr className="quotation-heading-group-row" data-trade={group.heading.toLowerCase()}><th colSpan={headers.length} scope="colgroup"><div className="quotation-heading-banner"><span>{group.heading}</span><small>{group.entries.length} {group.entries.length === 1 ? 'item' : 'items'}</small></div></th></tr>
        {group.entries.map(({ index }) => {
          const { item, cells, included, badges } = rows[index];
          return <tr key={item.id || item.field_id || index} className={!included ? 'opacity-65' : ''}>
            {cells.map((value, column) => (
              <td key={headers[column]}>
                {column === 2 ? (
                  <div className="qdi-desc-wrap">
                    {optionalSelectable && item.is_optional ? (
                      <label className="inline-flex cursor-pointer items-start gap-2">
                        <input
                          type="checkbox"
                          checked={included}
                          onChange={() => onToggleOptional?.(item.id)}
                          className="mt-0.5 h-4 w-4 rounded border-slate-300 text-indigo-600 accent-indigo-600"
                        />
                        <span className={!included ? 'line-through text-slate-500' : ''}>{value}</span>
                      </label>
                    ) : (
                      <span className={!included ? 'line-through text-slate-500' : ''}>{value}</span>
                    )}
                    {badges.length > 0 && (
                      <div className="qdi-badge-row">
                        {badges.map((badge) => (
                          <span key={badge.label} className={`qdi-pill ${badge.tone}`}>{badge.label}</span>
                        ))}
                      </div>
                    )}
                    {(item.images || []).length > 0 && (
                      <div className="mt-2">
                        <LineItemImageStrip images={item.images} compact itemLabel={value} />
                      </div>
                    )}
                  </div>
                ) : (
                  <span className={!included ? 'line-through text-slate-500' : ''}>{value}</span>
                )}
              </td>
            ))}
            {onView && <td><button className="bp-ui-icon-action" type="button" aria-label={`View work item ${index+1}`} onClick={()=>onView(item,index)}><Eye size={18} aria-hidden="true" /></button></td>}
          </tr>;
        })}
        <tr className="quotation-heading-subtotal-row"><td colSpan={headers.length - (onView ? 2 : 1)}>{group.heading} Subtotal</td><td className="quotation-heading-subtotal-amount">{money(group.netTotal)}</td>{onView && <td />}</tr>
      </Fragment>)}</tbody>
    </table></div>}
  </>;
}
