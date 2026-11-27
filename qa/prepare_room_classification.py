"""Prepare a reviewable patch only. Does not edit runtime source or apply migrations."""
from pathlib import Path
import difflib, ast

root = Path(__file__).resolve().parents[1]
out = root / 'docs/proposals/room-classification'
out.mkdir(parents=True, exist_ok=True)
changes = {}
def current(path): return (root / path).read_text(encoding='utf-8')
def proposed(path, text): changes[path] = text

utility = '''export const ROOM_CATEGORIES = [['INTERIOR', 'Interior'], ['EXTERIOR', 'Exterior'], ['OTHER', 'Others']];
export const roomCategoryLabel = value => ROOM_CATEGORIES.find(([id]) => id === value)?.[1] || 'Others';
export function roomCategory(room, surfaces = [], masters = []) {
  if (ROOM_CATEGORIES.some(([id]) => id === room?.painting_area)) return room.painting_area;
  const measured = [...new Set(surfaces.filter(surface => String(surface.room) === String(room?.id)).map(surface => surface.work_area).filter(Boolean))];
  if (measured.length === 1) return measured[0];
  if (measured.length > 1) return 'OTHER';
  return masters.find(master => String(master.id) === String(room?.room_type))?.painting_area || 'OTHER';
}
'''
proposed('frontend/src/utils/roomClassification.js', utility)

path = 'backend/quotations/models.py'
s = current(path)
s = s.replace('class Area(MasterDataBase):\n', 'class Area(MasterDataBase):\n    painting_area = models.CharField(max_length=10, choices=[("INTERIOR", "Interior"), ("EXTERIOR", "Exterior"), ("OTHER", "Others")], default="OTHER")\n', 1)
anchor = s.index('class PropertyRoom(models.Model):')
s = s[:anchor] + s[anchor:].replace('    section = models.CharField(max_length=150, blank=True)', '    painting_area = models.CharField(max_length=10, choices=[("INTERIOR", "Interior"), ("EXTERIOR", "Exterior"), ("OTHER", "Others")], blank=True, default="")\n    section = models.CharField(max_length=150, blank=True)', 1)
ast.parse(s)
proposed(path, s)
proposed('backend/quotations/migrations/0117_room_painting_area.py', '''from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('quotations', '0116_quotation_combined_discounts')]
    operations = [
        migrations.AddField(model_name='area', name='painting_area', field=models.CharField(max_length=10, choices=[('INTERIOR','Interior'),('EXTERIOR','Exterior'),('OTHER','Others')], default='OTHER')),
        migrations.AddField(model_name='propertyroom', name='painting_area', field=models.CharField(max_length=10, choices=[('INTERIOR','Interior'),('EXTERIOR','Exterior'),('OTHER','Others')], blank=True, default='')),
    ]
''')

path = 'frontend/src/pages/MeasurementCalculator.jsx'
s = current(path)
s = 'import { ROOM_CATEGORIES, roomCategory } from "../utils/roomClassification.js";\n' + s
s = s.replace('const blankArea = { name: "",', 'const blankArea = { painting_area: "", name: "",',1)
s = s.replace('      isCustom: !known, saveForFuture: false,', '      painting_area: roomCategory(area, surfaces, roomTypes), isCustom: !known, saveForFuture: false,',1)
s = s.replace('    if (!areaDraft.name.trim()) return;', '    if (!areaDraft.name.trim() || !ROOM_CATEGORIES.some(([value]) => value === areaDraft.painting_area)) return;',1)
s = s.replace('{ name: areaDraft.name.trim() })).data;', '{ name: areaDraft.name.trim(), painting_area:areaDraft.painting_area })).data;',1)
s = s.replace('name: areaDraft.name.trim(), section: areaDraft.section,', 'name: areaDraft.name.trim(), painting_area:areaDraft.painting_area, section: areaDraft.section,',1)
s = s.replace('      setActiveAreaId(String(saved.id));', '      setActiveAreaId(String(saved.id));\n      setPaintingArea(saved.painting_area === "EXTERIOR" ? "EXTERIOR" : "INTERIOR");',1)
# A room default sets new entry, never rewrites existing classified surfaces.
s = s.replace('  useEffect(() => { load(); }, [load]);', '  useEffect(() => { load(); }, [load]);\n  useEffect(() => {\n    const room = rooms.find(entry => String(entry.id) === String(activeAreaId));\n    if (!room) return;\n    const category = roomCategory(room, surfaces, roomTypes);\n    setPaintingArea(category === "EXTERIOR" ? "EXTERIOR" : "INTERIOR");\n  }, [activeAreaId]);',1)
s = s.replace('  return <DialogShell title={editing ? "Change Room" : "Add Room"} close={close}><form onSubmit={save} className="space-y-4 p-4 sm:p-6">', '  return <DialogShell title={editing ? "Change Room" : "Add Room"} close={close}><form onSubmit={save} className="space-y-4 p-4 sm:p-6">\n    <label className="block text-sm font-bold">Room Classification *<select required aria-label="Room Classification" value={draft.painting_area || ""} onChange={event => update("painting_area",event.target.value)} className={inputClass}><option value="">Choose classification</option>{ROOM_CATEGORIES.map(([value,label]) => <option key={value} value={value}>{label}</option>)}</select></label>\n    <p className="text-sm text-slate-600">Choose where this room belongs for this property. Utility and Balcony can be Interior or Exterior. Others keeps miscellaneous rooms together; choose the actual painting area when measuring their surfaces.</p>',1)
s = s.replace('{roomTypes.map((type) => <option key={type.id} value={type.name}>{type.name}</option>)}', '{ROOM_CATEGORIES.map(([category,label]) => <optgroup key={category} label={label}>{roomTypes.filter(type => (type.painting_area || "OTHER") === category).map(type => <option key={type.id} value={type.name}>{type.name}</option>)}</optgroup>)}',1)
s = s.replace('name: event.target.value, isCustom: false, saveForFuture: false', 'name: event.target.value, painting_area:current.painting_area || roomTypes.find(type => type.name === event.target.value)?.painting_area || "OTHER", isCustom: false, saveForFuture: false',1)
s = s.replace('Save this room type for future use', 'Save to Services & Rates → Rooms / Areas under this classification',1)
s = s.replace('    <button disabled={saving} className="min-h-12 w-full rounded-lg bg-[#176b9b] font-bold text-white disabled:opacity-50">{saving ? "Saving..." : editing ? "Save and Continue" : "Next"}</button>', '    <Link to="/master-services" className="inline-flex min-h-11 items-center font-bold text-[#176b9b]">Manage room types in Services &amp; Rates</Link>\n    <button disabled={saving} className="min-h-12 w-full rounded-lg bg-[#176b9b] font-bold text-white disabled:opacity-50">{saving ? "Saving..." : editing ? "Save and Continue" : "Next"}</button>',1)
proposed(path,s)

path = 'frontend/src/pages/MasterServices.jsx'
s = current(path)
s = 'import { ROOM_CATEGORIES, roomCategoryLabel } from "../utils/roomClassification.js";\n'+s
s = s.replace('const empty = { name: "",', 'const empty = { painting_area:"OTHER", name: "",',1)
s = s.replace('  const [statusFilter, setStatusFilter]', '  const [roomFilter, setRoomFilter] = useState("ALL");\n  const [statusFilter, setStatusFilter]',1)
s = s.replace('[search, categoryFilter, statusFilter]', '[search, categoryFilter, statusFilter, roomFilter]',1)
s = s.replace('      (statusFilter === "ALL"', '      (active.key !== "rooms" || roomFilter === "ALL" || (item.painting_area || "OTHER") === roomFilter) &&\n      (statusFilter === "ALL"',1)
s = s.replace('[items, search, categoryFilter, statusFilter]', '[items, search, categoryFilter, statusFilter, roomFilter, active.key]',1)
s = s.replace('      if (active.key === "apartments") {\n        payload.locality', '      if (active.key === "rooms") payload.painting_area = form.painting_area;\n      if (active.key === "apartments") {\n        payload.locality',1)
s = s.replace('setForm({ name: item.name,', 'setForm({ painting_area:item.painting_area || "OTHER", name: item.name,',1)
s = s.replace('          {usesServiceCategory && <Field', '          {active.key === "rooms" && <Field label="Room Classification"><select required aria-label="Master Room Classification" value={form.painting_area} onChange={event => setForm({...form,painting_area:event.target.value})}>{ROOM_CATEGORIES.map(([value,label]) => <option key={value} value={value}>{label}</option>)}</select></Field>}\n          {usesServiceCategory && <Field',1)
s = s.replace('        {usesServiceCategory && <div className="master-category-filters', '        {active.key === "rooms" && <div className="flex flex-wrap gap-2 border-b p-4" role="group" aria-label="Room classifications">{[["ALL","All Rooms"],...ROOM_CATEGORIES].map(([value,label]) => <button type="button" key={value} aria-pressed={roomFilter === value} onClick={() => setRoomFilter(value)} className={`min-h-11 rounded-xl border px-4 font-bold ${roomFilter === value ? "bg-[#176b9b] text-white" : "bg-white text-[#176b9b]"}`}>{label}</button>)}</div>}\n        {usesServiceCategory && <div className="master-category-filters',1)
# Category labels stay visible in both list and table without touching existing item IDs or order.
s = s.replace('category={categoryMap[String(item.service_category)]}', 'category={active.key === "rooms" ? roomCategoryLabel(item.painting_area) : categoryMap[String(item.service_category)]}',1)
s = s.replace('{active.key === "apartments" && <span', '{active.key === "rooms" && <span className="mt-1 block text-xs font-bold text-[#176b9b]">{roomCategoryLabel(item.painting_area)}</span>}{active.key === "apartments" && <span',1)
proposed(path,s)

diff=[]
for path,text in changes.items():
    original=current(path) if (root/path).exists() else ''
    diff.extend(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='a/'+path,tofile='b/'+path))
    target=out/'proposed-files'/path
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(text,encoding='utf-8')
    if path.endswith('.py'): ast.parse(text)
(out/'implementation.patch').write_text(''.join(diff),encoding='utf-8')
print('Prepared 5-file patch. No runtime code, database or migrations were changed.')
