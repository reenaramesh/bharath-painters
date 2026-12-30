import { useEffect, useState } from "react";
import { X } from "lucide-react";
import api from "../api/client";
import SearchableSelect from "./SearchableSelect";

export default function RoomForm({ initialValue, onSubmit, onClose, saving }) {
  const [types, setTypes] = useState([]); const [roomType, setRoomType] = useState("");
  useEffect(() => { api.get("/quotations/areas/").then(({ data }) => setTypes(data.results || data)); }, []);
  useEffect(() => { setRoomType(initialValue?.room_type ? String(initialValue.room_type) : ""); }, [initialValue]);
  const input = "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-slate-900";
  return <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/40"><div className="h-full w-full max-w-md overflow-y-auto bg-white"><div className="flex items-center justify-between border-b px-5 py-4"><div><h2 className="text-base font-semibold bp-ui-section-heading">{initialValue ? "Edit room" : "Add room"}</h2></div><button type="button" aria-label="Close" className="bp-ui-icon-action" onClick={onClose}><X className="h-4 w-4" /></button></div>
    <form onSubmit={(event) => { event.preventDefault(); const selected = types.find((type) => String(type.id) === roomType); if (selected) onSubmit({ room_type: Number(roomType), name: selected.name }); }} className="space-y-4 p-5"><label className="block text-sm font-medium">Room *<SearchableSelect value={roomType} options={types} onChange={(value) => setRoomType(String(value))} placeholder="Search room type" className={input} /></label>{!types.length && <p className="rounded-lg bg-amber-50 p-3 text-xs text-amber-800">Add room types in Services & Rates first.</p>}<div className="flex justify-end gap-2 border-t pt-4"><button type="button" onClick={onClose} className="bp-button bp-button-secondary bp-button-sm">Cancel</button><button disabled={saving || !roomType} className="bp-button bp-button-primary bp-button-sm disabled:opacity-50">{saving ? "Saving..." : "Save room"}</button></div></form>
  </div></div>;
}
