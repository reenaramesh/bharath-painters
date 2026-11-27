import { ROOM_CATEGORIES, roomCategory } from "../utils/roomClassification.js";
import { combinedSurfaceCategoryTotals } from "../utils/paintingMeasurements.js";
import { surfaceLabel } from "../utils/groupedQuotation.js";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import {
  ArrowLeft, Check, ChevronRight, Download, Eye, FilePlus2, Layers3, MoreHorizontal,
  Pencil, Plus, Ruler, Search, Trash2, X,
} from "lucide-react";
import api from "../api/client";
import { confirmAction } from "../utils/confirmAction.js";
import { previewPdf } from "../components/PdfPreview";
import { ErrorState, LoadingState, StatusBadge } from "../components/ui";
import "./quotation-measurement.css";
import { measurementRoomTable, roomMeasurementSurfaces } from "../utils/measurementRoomTable";
import useAuth from "../context/useAuth";
import OfflineQueueStatus from "../components/OfflineQueueStatus";
import { enqueueOfflineOperation, listOfflineOperations } from "../utils/offlineOperationQueue";
import { measurementEditState } from "../utils/measurementEditState.js";

const SURFACE_TYPES = [
  ["WALL", "Wall"], ["CEILING", "Ceiling"], ["FLOOR", "Floor"],
  ["WOOD_WORK", "Wood Work"], ["TILE", "Tile / Tiling"],
  ["WALLPAPER", "Wallpaper"], ["METAL", "Metal"], ["GLASS", "Glass"],
  ["DOOR", "Door"], ["WINDOW", "Window"], ["GATE", "Gate"], ["GRILL", "Grill / Railing"],
  ["BALCONY_SOFFIT", "Balcony ceiling"], ["STAIR_SOFFIT", "Staircase ceiling"], ["PORCH_CEILING", "Porch ceiling"], ["WATERPROOFING", "Floor / terrace waterproofing"], ["PARAPET", "Parapet wall"], ["COLUMN", "Column"], ["BEAM", "Beam"], ["OTHER", "Other"],
];
const DEDUCTION_TYPES = ["Window", "Door", "Wardrobe", "Vent", "Opening", "Skylight", "Stair Opening", "Other"];
const TYPE_LABELS = Object.fromEntries(SURFACE_TYPES);
const number = (value) => Number(value || 0);
const areaText = (value) => `${number(value).toFixed(0)} sq.ft`;
const requestMessage = (error, fallback) => {
  const data = error?.response?.data;
  if (typeof data === "string") return data;
  if (data && typeof data === "object") {
    const value = Object.values(data)[0];
    return Array.isArray(value) ? value[0] : typeof value === "string" ? value : fallback;
  }
  return fallback;
};
const groupKey = (surface) =>
  surface.surface_type === "OTHER"
    ? `OTHER:${surface.area_group_name || "Other"}`
    : surface.surface_type;
const groupLabel = (surface) =>
  surface.surface_type === "OTHER"
    ? surface.area_group_name || "Other"
    : TYPE_LABELS[surface.surface_type] || surface.surface_type.replaceAll("_", " ");
const openingKey = (opening, surface) => {
  const type = surface.surface_type === "OTHER" && /texture/i.test(surface.area_group_name || "") ? "OTHER" : opening.deduct_from_surface_type || surface.surface_type;
  const group = surface.surface_type === "OTHER" && /texture/i.test(surface.area_group_name || "") ? surface.area_group_name : opening.deduct_from_group_name || surface.area_group_name;
  return type === "OTHER" ? `OTHER:${group || "Other"}` : type;
};
const visibleSurface = (surface) =>
  surface.name !== "__ROOM_ADJUSTMENTS__" && number(surface.gross_area) > 0;

function summarize(surfaces) {
  const groups = new Map();
  surfaces.forEach((surface) => {
    const key = groupKey(surface);
    if (!groups.has(key)) groups.set(key, { key, label: groupLabel(surface), surfaces: [], deductions: [], additions: [] });
    const group = groups.get(key);
    if (visibleSurface(surface)) group.surfaces.push(surface);
    (surface.openings || []).forEach((opening) => {
      if (number(opening.area) <= 0 && number(opening.effective_deduction) <= 0) return;
      const target = openingKey(opening, surface);
      if (!groups.has(target)) groups.set(target, {
        key: target,
        label: target.startsWith("OTHER:") ? target.slice(6) : TYPE_LABELS[target] || target.replaceAll("_", " "),
        surfaces: [], deductions: [], additions: [],
      });
      groups.get(target)[opening.effect === "ADD" ? "additions" : "deductions"].push({ ...opening, parentSurface: surface });
    });
  });
  return [...groups.values()].map((group) => {
    const gross = group.surfaces.reduce((sum, item) => sum + number(item.gross_area), 0);
    const deduction = group.deductions.reduce((sum, item) => sum + number(item.effective_deduction), 0);
    const addition = group.additions.reduce((sum, item) => sum + number(item.area), 0);
    return { ...group, gross, deduction, addition, net: Math.max(0, gross - deduction + addition) };
  }).filter((group) => group.surfaces.length || group.deductions.length || group.additions.length);
}

const blankSurface = { surfaceLabel: "Wall", name: "", length: "", breadth: "", quantity: 1 };
const blankDeduction = { type: "Window", name: "", width: "", height: "", quantity: 1, target: "", deduct: true };
const blankArea = { painting_area: "INTERIOR", name: "", section: "", description: "", isCustom: true, saveForFuture: false };
const QUICK_ROOM_PRESETS = [
  { name: "Living Room", painting_area: "INTERIOR" },
  { name: "Master Bedroom", painting_area: "INTERIOR" },
  { name: "Bedroom", painting_area: "INTERIOR" },
  { name: "Kitchen", painting_area: "INTERIOR" },
  { name: "Bathroom", painting_area: "INTERIOR" },
  { name: "Balcony", painting_area: "EXTERIOR" },
  { name: "Exterior Wall", painting_area: "EXTERIOR" },
];
const QUICK_SURFACE_PILLS = ["Wall", "Ceiling", "Texture Walls", "Floor", "Wood Work", "Metal", "Waterproofing"];

export default function MeasurementCalculator() {
  const { user } = useAuth();
  const { id } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const measurementId = searchParams.get("measurement") || "";
  const isNew = searchParams.get("new") === "1";
  const [property, setProperty] = useState(null);
  const [record, setRecord] = useState(null);
  const [rooms, setRooms] = useState([]);
  const [surfaces, setSurfaces] = useState([]);
  const [roomTypes, setRoomTypes] = useState([]);
  const [surfaceTypes, setSurfaceTypes] = useState([]);
  const [activeAreaId, setActiveAreaId] = useState("");
  const roomDefaultApplied = useRef("");
  const [paintingArea, setPaintingArea] = useState("");
  const [tab, setTab] = useState("surfaces");
  const [dialog, setDialog] = useState("");
  const [viewingArea, setViewingArea] = useState(null);
  const [areaDraft, setAreaDraft] = useState(blankArea);
  const [surfaceDraft, setSurfaceDraft] = useState(blankSurface);
  const createSurfaceKey = useRef("");
  const [deductionDraft, setDeductionDraft] = useState(blankDeduction);
  const [editing, setEditing] = useState(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [pendingRoomName, setPendingRoomName] = useState("");

  const query = useMemo(() => measurementId ? { measurement: measurementId } : isNew ? { new: 1 } : {}, [measurementId, isNew]);
  const createRoomKey = useRef("");
  const refreshPendingRoom = useCallback(async (serverRooms = null) => {
    if (!user?.id) return;
    try {
      const queued = await listOfflineOperations(user.id);
      const roomRows = queued.filter(row => row.kind === "measurement" && row.endpoint.includes(`/properties/${id}/rooms/`)
        && (measurementId ? row.endpoint.includes(`measurement=${measurementId}`) : row.endpoint.includes("new=1")));
      const active = roomRows.find(row => ["PENDING", "AUTH_REQUIRED", "CONFLICT"].includes(row.state));
      if (active) { setPendingRoomName(active.payload?.name || "New room"); return; }
      const synced = roomRows.find(row => row.state === "SYNCED");
      if (synced && serverRooms?.some(room => room.name === synced.payload?.name)) {
        setPendingRoomName("");
        setNotice("Your offline room is synced. You can add its surfaces now.");
      } else if (!synced) setPendingRoomName("");
    } catch { /* The offline queue panel reports storage failures separately. */ }
  }, [id, measurementId, user?.id]);
  const load = useCallback(async () => {
    try {
      const calls = [
        api.get(`/quotations/properties/${id}/`),
        api.get(`/quotations/properties/${id}/rooms/`, { params: query }),
        api.get(`/quotations/properties/${id}/measurements/`, { params: query }),
        api.get("/quotations/areas/"),
        api.get("/quotations/measurement-surface-types/"),
      ];
      if (measurementId) calls.push(api.get(`/quotations/measurement-records/${measurementId}/`));
      const [propertyResult, roomResult, surfaceResult, areaTypeResult, surfaceTypeResult, recordResult] = await Promise.all(calls);
      setProperty(propertyResult.data);
      setRooms(roomResult.data.results || roomResult.data);
      setSurfaces(surfaceResult.data.results || surfaceResult.data);
      setRoomTypes(areaTypeResult.data.results || areaTypeResult.data);
      setSurfaceTypes(surfaceTypeResult.data.results || surfaceTypeResult.data);
      setRecord(recordResult?.data || null);
      const loadedSurfaces = surfaceResult.data.results || surfaceResult.data;
      const loadedRooms = roomResult.data.results || roomResult.data;
      await refreshPendingRoom(loadedRooms);
      const loadedRecordId = loadedSurfaces[0]?.measurement_record || loadedRooms[0]?.measurement_record;
      if (!measurementId && loadedRecordId) setSearchParams({ measurement: String(loadedRecordId) }, { replace: true });
      setError("");
    } catch {
      setError("Room Measurements could not be loaded.");
    }
  }, [id, measurementId, query, refreshPendingRoom, setSearchParams]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { void refreshPendingRoom(); }, [refreshPendingRoom]);
  useEffect(() => {
    if (!activeAreaId) { roomDefaultApplied.current = ""; return; }
    if (roomDefaultApplied.current === activeAreaId) return;
    const room = rooms.find(entry => String(entry.id) === String(activeAreaId));
    if (!room) return;
    roomDefaultApplied.current = activeAreaId;
    const category = roomCategory(room, surfaces, roomTypes);
    setPaintingArea(category === "EXTERIOR" ? "EXTERIOR" : "INTERIOR");
  }, [activeAreaId, rooms, surfaces, roomTypes]);
  const workArea = activeAreaId === "exterior" ? "EXTERIOR" : paintingArea || (property?.measurement_type === "EXTERIOR" ? "EXTERIOR" : "INTERIOR");
  const categoryTotals = useMemo(() => combinedSurfaceCategoryTotals(surfaces), [surfaces]);
  const hasLegacyExterior = surfaces.some((surface) => surface.work_area === "EXTERIOR" && !surface.room);
  const areas = useMemo(() => [
    ...rooms,
    ...(hasLegacyExterior ? [{ id: "exterior", name: "Exterior", section: "", description: "", legacy: true }] : []),
  ], [rooms, hasLegacyExterior]);
  const activeArea = areas.find((area) => String(area.id) === String(activeAreaId));
  const areaSurfaces = useMemo(() => roomMeasurementSurfaces(surfaces, activeAreaId), [surfaces, activeAreaId]);
  const activeGroups = useMemo(() => summarize(areaSurfaces), [areaSurfaces]);
  const areaSummaries = useMemo(() => new Map(areas.map((area) => {
    const own = roomMeasurementSurfaces(surfaces, area.id);
    const groups = summarize(own);
    return [String(area.id), {
      groups,
      gross: groups.reduce((sum, group) => sum + group.gross, 0),
      deductions: groups.reduce((sum, group) => sum + group.deductions.length, 0),
      deductionArea: groups.reduce((sum, group) => sum + group.deduction, 0),
      additionArea: groups.reduce((sum, group) => sum + group.addition, 0),
      net: groups.reduce((sum, group) => sum + group.net, 0),
      surfaceCount: own.filter(visibleSurface).length,
    }];
  })), [areas, surfaces]);
  const totals = useMemo(() => [...areaSummaries.values()].reduce((sum, item) => ({
    gross: sum.gross + item.gross,
    net: sum.net + item.net,
    surfaces: sum.surfaces + item.surfaceCount,
    deductions: sum.deductions + item.deductions,
  }), { gross: 0, net: 0, surfaces: 0, deductions: 0 }), [areaSummaries]);
  const activeSummary = areaSummaries.get(String(activeAreaId)) || { gross: 0, net: 0, deductionArea: 0, additionArea: 0 };
  const uniqueRoomTypes = roomTypes.filter((type, index, values) =>
    values.findIndex((item) => item.name.trim().toLowerCase() === type.name.trim().toLowerCase()) === index
  );
  const selectableRoomTypes = uniqueRoomTypes.filter((type) =>
    editing || !rooms.some((room) => room.name.trim().toLowerCase() === type.name.trim().toLowerCase())
  );

  function allowMeasurementEdit() {
    const state = measurementEditState(property, record);
    if (!state.readOnly) return true;
    setError(state.reason);
    return false;
  }

  async function submitMeasurement() {
    if (!measurementEditState(property, record).canSubmit) {
      if (!record?.submitted_at) setError("Measurement editing is temporarily unavailable. Saved calculations can still be viewed.");
      return;
    }
    const recordId = record?.id || measurementId || surfaces[0]?.measurement_record || rooms[0]?.measurement_record;
    if (!recordId) return;
    setSaving(true);
    setError("");
    try {
      const { data } = await api.post(`/quotations/measurement-records/${recordId}/submit/`);
      setRecord(data);
      if (!measurementId) setSearchParams({ measurement: String(recordId) }, { replace: true });
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Room Measurements could not be submitted.");
    } finally {
      setSaving(false);
    }
  }

  async function downloadPdf() {
    if (isNew && !measurementId) {
      setError("Add and measure the first room before viewing the PDF.");
      return;
    }
    try {
      const response = await api.get(`/quotations/properties/${id}/measurements/pdf/`, {
        params: measurementId ? { measurement: measurementId } : {},
        responseType: "blob",
      });
      previewPdf(response.data, `${record?.reference_no || property?.name || "room-measurements"}.pdf`);
    } catch { setError("Room Measurements PDF could not be previewed."); }
  }

  function nextAvailableRoomName(baseName) {
    const trimmed = baseName.trim();
    const existing = new Set(rooms.map((room) => room.name.trim().toLowerCase()));
    if (!existing.has(trimmed.toLowerCase())) return trimmed;
    let index = 2;
    while (existing.has(`${trimmed} ${index}`.toLowerCase())) index += 1;
    return `${trimmed} ${index}`;
  }

  async function createOrUpdateArea({ name, painting_area, section = "", description = "", isCustom = true, isEditing = null }) {
    if (!allowMeasurementEdit()) return false;
    const cleanName = name.trim();
    if (!cleanName) return false;
    const classification = ROOM_CATEGORIES.some(([value]) => value === painting_area)
      ? painting_area
      : roomTypes.find((type) => type.name.trim().toLowerCase() === cleanName.toLowerCase())?.painting_area || "INTERIOR";
    setSaving(true);
    let payload = null;
    try {
      let roomType = (isEditing?.name === cleanName ? isEditing.room_type : null)
        || roomTypes.find((item) => item.name.toLowerCase() === cleanName.toLowerCase())?.id
        || null;
      if (!isEditing) createRoomKey.current = createRoomKey.current || globalThis.crypto?.randomUUID?.() || `room-${Date.now()}-${Math.random().toString(16).slice(2)}`;
      if ((isCustom || !roomType) && !roomType && globalThis.navigator?.onLine !== false) {
        try {
          const savedType = (await api.post("/quotations/areas/", { name: cleanName, painting_area: classification })).data;
          roomType = savedType.id;
        } catch { /* Proceed cleanly even if type creation fails or already exists */ }
      }
      payload = {
        name: cleanName,
        painting_area: classification,
        section,
        description,
        room_type: roomType,
      };
      if (!isEditing) payload.idempotency_key = createRoomKey.current;
      const saved = isEditing
        ? (await api.patch(`/quotations/rooms/${isEditing.id}/`, payload)).data
        : (await api.post(`/quotations/properties/${id}/rooms/`, payload, { params: query })).data;
      if (!measurementId && saved.measurement_record) setSearchParams({ measurement: String(saved.measurement_record) });
      else await load();
      setActiveAreaId(String(saved.id));
      setPaintingArea(saved.painting_area === "EXTERIOR" ? "EXTERIOR" : "INTERIOR");
      setTab("surfaces");
      setDialog("");
      setEditing(null);
      if (!isEditing) createRoomKey.current = "";
      setError("");
      return true;
    } catch (requestError) {
      if (!isEditing && payload && user?.id && !requestError.response) {
        try {
          const endpoint = `/quotations/properties/${id}/rooms/${measurementId ? `?measurement=${measurementId}` : isNew ? "?new=1" : ""}`;
          await enqueueOfflineOperation({
            actorId: user.id, kind: "measurement", endpoint, method: "POST", payload,
            dedupeKey: `room-create:${createRoomKey.current}`,
            reviewPath: `/properties/${id}/measurements${measurementId ? `?measurement=${measurementId}` : ""}`,
          });
          setPendingRoomName(payload.name);
          setNotice("Room saved offline as Pending Sync. Refresh once online to start adding surfaces.");
          setDialog(""); setEditing(null); setError(""); createRoomKey.current = "";
          await refreshPendingRoom();
          return true;
        } catch (queueError) { setError(queueError.message || "Room could not be saved offline."); }
      } else setError(requestMessage(requestError, "Room could not be saved."));
      return false;
    } finally { setSaving(false); }
  }

  async function quickAddRoom(preset) {
    if (saving || pendingRoomName) return;
    await createOrUpdateArea({
      name: nextAvailableRoomName(preset.name),
      painting_area: preset.painting_area,
      isCustom: true,
    });
  }

  async function openAreaDialog(area = null) {
    if (!allowMeasurementEdit()) return;
    let availableRoomTypes = roomTypes;
    if (globalThis.navigator?.onLine !== false) {
      try {
        const {data} = await api.get("/quotations/areas/");
        availableRoomTypes = data.results || data;
        setRoomTypes(availableRoomTypes);
      } catch { setError("Room sections could not be refreshed. Please retry Add Room."); return; }
    }
    setEditing(area);
    const known = area && availableRoomTypes.some((item) => item.name.toLowerCase() === area.name.toLowerCase());
    setAreaDraft(area ? {
      name: area.name, section: area.section || "", description: area.description || "",
      painting_area: roomCategory(area, surfaces, availableRoomTypes), isCustom: !known, saveForFuture: false,
    } : blankArea);
    setDialog("area");
  }
  async function saveArea(event) {
    event.preventDefault();
    await createOrUpdateArea({
      name: areaDraft.name,
      painting_area: areaDraft.painting_area || "INTERIOR",
      section: areaDraft.section,
      description: areaDraft.description,
      isCustom: areaDraft.isCustom,
      isEditing: editing,
    });
  }
  async function deleteArea(area) {
    if (!allowMeasurementEdit()) return;
    if (area.legacy || !await confirmAction({ question: "Are you sure you want to delete this area?", detail: `${area.name}. Every surface and deduction inside it will also be deleted.` })) return;
    try {
      await api.delete(`/quotations/rooms/${area.id}/`);
      if (String(activeAreaId) === String(area.id)) setActiveAreaId("");
      await load();
    } catch (requestError) { setError(requestMessage(requestError, "Area could not be deleted.")); }
  }

  function openSurfaceDialog(surface = null, preferredGroup = null) {
    if (!allowMeasurementEdit()) return;
    const label = surface ? groupLabel(surface) : preferredGroup?.label || "Wall";
    setEditing(surface);
    createSurfaceKey.current = surface ? "" : createSurfaceKey.current || globalThis.crypto?.randomUUID?.() || `surface-${Date.now()}-${Math.random().toString(16).slice(2)}`;
    setSurfaceDraft(surface ? {
      work_area: surface.work_area || workArea, surfaceLabel: label, name: surface.name, length: String(surface.length || ""),
      breadth: String(surface.breadth || ""), quantity: surface.quantity || 1, manual_area:String(surface.manual_area || ""),
    } : {
      ...blankSurface, work_area:workArea,
      surfaceLabel: label,
      name: `${label} ${(preferredGroup?.surfaces?.length || activeGroups.find((group) => group.label === label)?.surfaces?.length || 0) + 1}`,
    });
    setDialog("surface");
  }
  function resolveSurfaceType(label) {
    const found = SURFACE_TYPES.find(([, name]) => name.toLowerCase() === label.trim().toLowerCase());
    if (!found && ["grill", "grills", "railing"].includes(label.trim().toLowerCase())) {
      return ["GRILL", label.trim()];
    }
    return found || ["OTHER", label.trim()];
  }
  async function saveSurface(event) {
    event.preventDefault();
    if (!allowMeasurementEdit()) return;
    const [surfaceType, selectedLabel] = resolveSurfaceType(surfaceDraft.surfaceLabel);
    if (!selectedLabel) {
      setError("Select or enter a surface type.");
      return;
    }
    if (number(surfaceDraft.manual_area) <= 0 && (number(surfaceDraft.length) <= 0 || number(surfaceDraft.breadth) <= 0)) {
      setError("Enter a valid length and width / height greater than zero.");
      return;
    }
    setSaving(true);
    try {
      const payload = {
        work_area: surfaceDraft.work_area || workArea, surface_type: surfaceType,
        area_group_name: surfaceType === "OTHER" ? selectedLabel : "",
        name: surfaceDraft.name.trim() || `${selectedLabel} 1`,
        length: number(surfaceDraft.length), breadth: number(surfaceDraft.breadth),
        manual_area: number(surfaceDraft.manual_area), quantity: Math.max(1, parseInt(surfaceDraft.quantity, 10) || 1),
        paintable_sides: editing?.paintable_sides || 1, room: activeAreaId === "exterior" ? null : Number(activeAreaId),
      };
      if (!editing) payload.idempotency_key = createSurfaceKey.current;
      if (editing?.updated_at) payload.expected_updated_at = editing.updated_at;
      const saved = editing
        ? (await api.patch(`/quotations/measurements/${editing.id}/`, payload)).data
        : (await api.post(`/quotations/properties/${id}/measurements/`, payload, { params: query })).data;
      if (!measurementId && saved.measurement_record) setSearchParams({ measurement: String(saved.measurement_record) });
      else await load();
      setDialog("");
      setEditing(null);
      if (!editing) createSurfaceKey.current = "";
      setError("");
    } catch (requestError) {
      if (!requestError.response && user?.id && (editing || createSurfaceKey.current)) {
        try {
          const endpoint = editing
            ? `/quotations/measurements/${editing.id}/`
            : `/quotations/properties/${id}/measurements/${measurementId ? `?measurement=${measurementId}` : "?new=1"}`;
          await enqueueOfflineOperation({
            actorId: user.id, kind: "measurement", endpoint, method: editing ? "PATCH" : "POST", payload,
            expectedVersion: editing?.updated_at || null,
            dedupeKey: editing ? `surface:${editing.id}` : `surface-create:${createSurfaceKey.current}`,
            reviewPath: `/properties/${id}/measurements${measurementId ? `?measurement=${measurementId}` : ""}`,
          });
          setNotice(editing
            ? "Measurement change saved on this device. It will sync when the app is online; a version conflict will need review."
            : "New surface saved on this device as Pending Sync. A stable request key prevents duplicate surfaces when it retries.");
          setDialog(""); setEditing(null); setError("");
          if (!editing) createSurfaceKey.current = "";
          return;
        } catch (queueError) { setError(queueError.message || "Measurement could not be saved offline."); }
      } else setError(requestMessage(requestError, "Surface could not be saved."));
    }
    finally { setSaving(false); }
  }
  async function saveSurfaceBatch(surfaceLabel, rows, saveForFuture = false) {
    if (!allowMeasurementEdit()) return;
    const [surfaceType, selectedLabel] = resolveSurfaceType(surfaceLabel);
    const completed = rows.filter((row) =>
      row.name.trim() && number(row.length) > 0 && number(row.breadth) > 0
    );
    if (!selectedLabel || !completed.length || completed.length !== rows.length) {
      setError("Complete every surface line with a name, length and width / height.");
      return false;
    }
    setSaving(true);
    try {
      if (surfaceType === "OTHER" && saveForFuture) {
        const savedType = (await api.post("/quotations/measurement-surface-types/", { name: selectedLabel })).data;
        setSurfaceTypes((current) => current.some((item) => item.id === savedType.id) ? current : [...current, savedType]);
      }
      let activeRecordId = measurementId;
      for (const row of completed) {
        const response = await api.post(`/quotations/properties/${id}/measurements/`, {
          work_area: workArea,
          surface_type: surfaceType,
          area_group_name: surfaceType === "OTHER" ? selectedLabel : "",
          name: row.name.trim(),
          length: number(row.length),
          breadth: number(row.breadth),
          manual_area: 0,
          quantity: Math.max(1, parseInt(row.quantity, 10) || 1),
          paintable_sides: 1,
          room: activeAreaId === "exterior" ? null : Number(activeAreaId),
        }, { params: activeRecordId ? { measurement: activeRecordId } : { new: 1 } });
        activeRecordId = activeRecordId || response.data.measurement_record;
      }
      if (!measurementId && activeRecordId) setSearchParams({ measurement: String(activeRecordId) });
      else await load();
      setError("");
      return true;
    } catch (requestError) {
      setError(requestMessage(requestError, "Surface measurements could not be saved."));
      await load();
      return false;
    } finally { setSaving(false); }
  }
  async function deleteSurface(surface) {
    if (!allowMeasurementEdit()) return;
    if ((surface.openings || []).length) {
      setError("Delete the deductions linked to this surface group before deleting this surface.");
      return;
    }
    if (!await confirmAction({ question: "Are you sure you want to delete this surface?", detail: surface.name })) return;
    try { await api.delete(`/quotations/measurements/${surface.id}/`); await load(); }
    catch (requestError) { setError(requestMessage(requestError, "Surface could not be deleted.")); }
  }

  function openDeductionDialog(opening = null, group = null) {
    if (!allowMeasurementEdit()) return;
    const target = opening ? openingKey(opening, opening.parentSurface) : group?.key || activeGroups[0]?.key || "";
    setEditing(opening);
    setDeductionDraft(opening ? {
      type: opening.opening_type === "STAIR_OPENING" ? "Stair Opening" : opening.opening_type.charAt(0) + opening.opening_type.slice(1).toLowerCase(),
      name: opening.name || "", width: String(opening.width || ""), height: String(opening.height || ""),
      quantity: opening.quantity || 1, target, deduct: opening.effect !== "ADD",
    } : { ...blankDeduction, target });
    setDialog("deduction");
  }
  async function saveDeduction(event) {
    event.preventDefault();
    if (!allowMeasurementEdit()) return;
    const group = activeGroups.find((item) => item.key === deductionDraft.target);
    const anchor = group?.surfaces[0];
    if (!anchor) { setError("Add a surface before adding a deduction to it."); return; }
    setSaving(true);
    try {
      const custom = group.key.startsWith("OTHER:");
      const payload = {
        opening_type: deductionDraft.type.toUpperCase().replaceAll(" ", "_"),
        name: deductionDraft.name.trim() || deductionDraft.type,
        width: number(deductionDraft.width), height: number(deductionDraft.height),
        quantity: Math.max(1, parseInt(deductionDraft.quantity, 10) || 1),
        deduction_mode: deductionDraft.deduct ? "FULL" : "IGNORE",
        deduction_percentage: deductionDraft.deduct ? 100 : 0,
        effect: deductionDraft.deduct ? "DEDUCT" : "ADD",
        deduct_from_surface_type: custom ? "OTHER" : group.key,
        deduct_from_group_name: custom ? group.label : "",
      };
      if (editing && openingKey(editing, editing.parentSurface) === group.key) {
        await api.patch(`/quotations/measurement-openings/${editing.id}/`, payload);
      } else {
        if (editing) await api.delete(`/quotations/measurement-openings/${editing.id}/`);
        await api.post(`/quotations/measurements/${anchor.id}/openings/`, payload);
      }
      await load();
      setDialog("");
      setEditing(null);
      setError("");
    } catch (requestError) { setError(requestMessage(requestError, "Deduction could not be saved.")); }
    finally { setSaving(false); }
  }
  async function deleteDeduction(opening) {
    if (!allowMeasurementEdit()) return;
    if (!await confirmAction({ question: "Are you sure you want to delete this deduction?", detail: opening.name || opening.opening_type })) return;
    try { await api.delete(`/quotations/measurement-openings/${opening.id}/`); await load(); }
    catch (requestError) { setError(requestMessage(requestError, "Deduction could not be deleted.")); }
  }

  if (!property) return error ? <ErrorState message={error} onRetry={load} /> : <LoadingState label="Loading Room Measurements..." />;
  const linearUnit = property.linear_unit_label || (property.measurement_unit === "METRES" ? "m" : "ft");
  const liveMultiplier = property.measurement_unit === "METRES" ? 10.7639104167 : 1;
  const liveSurfaceArea = (number(surfaceDraft.manual_area) || number(surfaceDraft.length) * number(surfaceDraft.breadth)) * Math.max(1, number(surfaceDraft.quantity)) * (editing?.paintable_sides || 1) * liveMultiplier;
  const liveDeductionArea = number(deductionDraft.width) * number(deductionDraft.height) * Math.max(1, number(deductionDraft.quantity)) * liveMultiplier;

  const savedTotals = categoryTotals.overall > 0 ? (
    <section className="measurement-saved-totals" aria-label="Saved measurement totals">
      <div className="measurement-category-totals">
        {categoryTotals.categories.map(entry => <div key={entry.surface} className="measurement-category-total">
          <span>{surfaceLabel(entry.surface)}</span>
          <strong>{entry.quantity.toLocaleString("en-IN")} sq.ft</strong>
        </div>)}
      </div>
      <p className="mt-3 text-sm font-semibold">Overall saved net area: {categoryTotals.overall.toLocaleString("en-IN")} sq.ft</p>
    </section>
  ) : null;

  return (
    <main className="bp-calculator quotation-measurement-page bp-measurement-calculator -m-4 min-h-screen bg-[var(--bp-canvas,#F8FAFC)] pb-24 text-[var(--bp-ink,#0F172A)] sm:-m-6 sm:p-6 lg:-m-8 lg:p-8">
      <div className="mx-auto max-w-7xl p-4 sm:p-0">
        <OfflineQueueStatus actorId={user?.id} />
        {property?.measurement_editing_available === false && <p role="status" className="mb-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">Saved measurements are view-only right now.</p>}
        {record?.status === "LOCKED" && property?.measurement_editing_available !== false && <p role="status" className="mb-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">These Room Measurements are linked to a quotation and cannot be edited.</p>}
        {notice && <p role="status" className="mb-3 rounded-xl border border-orange-200 bg-orange-50 p-3 text-sm text-orange-950">{notice}</p>}
        {pendingRoomName && <div role="status" className="mb-3 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950"><span><b>Room pending sync:</b> {pendingRoomName}. Sync and refresh this property before adding surfaces.</span><button type="button" onClick={() => void load()} className="min-h-10 rounded-lg border border-amber-300 bg-white px-3 font-semibold">Refresh property</button></div>}
        {!activeArea ? (
          <AreaList property={property} record={record} areas={areas} summaries={areaSummaries}
            pendingRoomName={pendingRoomName}
            totals={totals} openArea={openAreaDialog} quickAddRoom={quickAddRoom} deleteArea={deleteArea}
            viewArea={setViewingArea} editArea={(area) => { setActiveAreaId(String(area.id)); if (area.legacy) setPaintingArea("EXTERIOR"); setTab("surfaces"); }}
            downloadPdf={downloadPdf} submitMeasurement={submitMeasurement} submitting={saving} measurementId={measurementId} isNew={isNew} savedTotals={savedTotals} />
        ) : (
          <AreaDetail area={activeArea} areas={areas} summaries={areaSummaries} property={property} record={record} groups={activeGroups} summary={activeSummary} tab={tab}
            setTab={setTab} back={() => setActiveAreaId("")}
            selectArea={(nextArea) => { setActiveAreaId(String(nextArea.id)); if (nextArea.legacy) setPaintingArea("EXTERIOR"); }}
            addRoom={() => openAreaDialog()}
            editRoom={() => openAreaDialog(activeArea)}
            editSurface={openSurfaceDialog}
            deleteSurface={deleteSurface} addDeduction={(group) => openDeductionDialog(null, group)}
            editDeduction={openDeductionDialog} deleteDeduction={deleteDeduction}
            surfaceTypes={surfaceTypes} saveSurfaceBatch={saveSurfaceBatch}
            saving={saving} unit={linearUnit} multiplier={liveMultiplier} />
        )}
        {error && <div className="fixed inset-x-4 top-4 z-[80] mx-auto flex max-w-xl items-start justify-between gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 shadow-xl"><span>{error}</span><button className="bp-ui-icon-action" onClick={() => setError("")}><X className="h-4 w-4" /></button></div>}
      </div>
      {activeArea && <div className="fixed inset-x-0 bottom-0 z-40 border-t border-slate-200 bg-[var(--bp-card,#ffffff)] px-4 py-3 shadow-[0_-8px_25px_rgba(15,23,42,.10)] md:hidden">
        <button onClick={() => setActiveAreaId("")} className="inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-[var(--bp-brand,#EA580C)] px-6 font-bold text-white bp-ui-action"><Check className="h-5 w-5" />Done — All Rooms</button>
      </div>}
      {dialog === "area" && <AreaDialog draft={areaDraft} setDraft={setAreaDraft} editing={editing} save={saveArea} quickAddRoom={quickAddRoom} pendingRoomName={pendingRoomName} close={() => setDialog("")} saving={saving} roomTypes={selectableRoomTypes} />}
      {dialog === "surface" && <SurfaceDialog draft={surfaceDraft} setDraft={setSurfaceDraft} save={saveSurface} close={() => setDialog("")} saving={saving} unit={linearUnit} liveArea={liveSurfaceArea} editing={editing} />}
      {dialog === "deduction" && <DeductionDialog draft={deductionDraft} setDraft={setDeductionDraft} groups={activeGroups} save={saveDeduction} close={() => setDialog("")} saving={saving} unit={linearUnit} liveArea={liveDeductionArea} editing={editing} />}
      {viewingArea && <AreaViewDialog area={viewingArea} summary={areaSummaries.get(String(viewingArea.id))} readOnly={measurementEditState(property, record).readOnly} close={() => setViewingArea(null)} edit={() => { setViewingArea(null); setActiveAreaId(String(viewingArea.id)); setTab("surfaces"); }} />}
    </main>
  );
}

function AreaActions({ area, viewArea, editArea, deleteArea, readOnly = false }) {
  const menuRef = useRef(null);
  useEffect(() => {
    const dismiss = (event) => {
      const menu = menuRef.current;
      if (!menu?.open) return;
      if (event.type === "keydown") {
        if (event.key !== "Escape") return;
        event.preventDefault();
        menu.open = false;
        menu.querySelector("summary")?.focus();
      } else if (!menu.contains(event.target)) menu.open = false;
    };
    document.addEventListener("pointerdown", dismiss);
    document.addEventListener("keydown", dismiss);
    return () => {
      document.removeEventListener("pointerdown", dismiss);
      document.removeEventListener("keydown", dismiss);
    };
  }, []);
  const act = (action) => {
    menuRef.current.open = false;
    menuRef.current.querySelector("summary")?.focus();
    action(area);
  };
  return <details ref={menuRef} className="measurement-area-actions" onBlur={(event) => {
    if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false;
  }}>
    <summary title="Room actions" aria-label={`Actions for ${area.name}`} className="bp-ui-icon-action"><MoreHorizontal className="h-5 w-5" /></summary>
    <div className="measurement-area-action-list" role="group" aria-label={`Actions for ${area.name}`}>
      <button type="button" onClick={() => act(viewArea)}><Eye className="h-5 w-5" />View</button>
      <button type="button" disabled={readOnly} onClick={() => act(editArea)}><Pencil className="h-5 w-5" />Edit</button>
      {!area.legacy && <button type="button" className="measurement-area-action-delete" disabled={readOnly} onClick={() => act(deleteArea)}><Trash2 className="h-5 w-5" />Delete</button>}
    </div>
  </details>;
}

function MeasurementStepBar({ step = 1 }) {
  const steps = [
    { num: 1, label: "Add rooms" },
    { num: 2, label: "Measure walls & openings" },
    { num: 3, label: "Save & create quote" },
  ];
  return (
    <ol className="flex flex-wrap items-center gap-2 rounded-2xl border border-slate-200 bg-[var(--bp-card,#fff)] p-3 text-xs font-semibold shadow-sm" aria-label="Measurement steps">
      {steps.map((item) => {
        const done = item.num < step;
        const active = item.num === step;
        return (
          <li
            key={item.num}
            aria-current={active ? "step" : undefined}
            className={`flex min-h-10 items-center gap-2 rounded-xl border px-3 py-1.5 ${
              done
                ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                : active
                  ? "border-[var(--bp-brand,#EA580C)] bg-orange-50 text-[var(--bp-brand-dark,#C2410C)]"
                  : "border-slate-200 bg-slate-50 text-slate-500"
            }`}
          >
            <span className={`grid h-5 w-5 shrink-0 place-items-center rounded-full text-[11px] font-bold ${
              done ? "bg-emerald-600 text-white" : active ? "bg-[var(--bp-brand,#EA580C)] text-white" : "bg-slate-200 text-slate-600"
            }`}>
              {done ? <Check className="h-3 w-3" /> : item.num}
            </span>
            <span>{item.label}</span>
          </li>
        );
      })}
    </ol>
  );
}

function AreaList({ property, record, areas, summaries, totals, openArea, quickAddRoom, deleteArea, viewArea, editArea, downloadPdf, submitMeasurement, submitting, measurementId, isNew, savedTotals, pendingRoomName }) {
  const editState = measurementEditState(property, record);
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileTab, setMobileTab] = useState("rooms");
  const waitingForFirstSave = isNew && !measurementId;
  const roomTable = measurementRoomTable(areas, summaries);
  const step = totals.surfaces > 0 ? (editState.status === "SUBMITTED" || editState.status === "LOCKED" ? 3 : 2) : areas.length > 0 ? 2 : 1;
  const goBack = () => {
    if (location.key && location.key !== "default") navigate(-1);
    else navigate(`/properties/${property.id}`);
  };
  return <div className="space-y-4">
    <header className="measurement-header">
      <button type="button" onClick={goBack} className="measurement-back bp-ui-action"><ArrowLeft aria-hidden="true" />Properties</button>
      <div className="measurement-header-main">
        <div className="measurement-heading">
          <div className="measurement-title-row"><h1 className="bp-ui-page-title">Room Measurements</h1><StatusBadge status={editState.status} tone={editState.tone} /></div>
          <p className="measurement-property">{property.name || property.property_type}</p>
          <p className="measurement-meta">{[record?.reference_no, property.property_type, property.city].filter(Boolean).join(" · ")}</p>
        </div>
        <div className="measurement-area-meter"><div><p>Total measured area</p><strong className="measurement-area-value">{areaText(totals.net)}</strong><p>{areas.length} rooms · {totals.surfaces} surfaces · {totals.deductions} deductions</p></div><Ruler aria-hidden="true" /></div>
      </div>
      {totals.surfaces > 0 ? (
        <div className="measurement-actions">
          <button type="button" onClick={submitMeasurement} disabled={!editState.canSubmit || submitting} aria-busy={submitting} className="measurement-action measurement-action-primary measurement-submit bp-ui-action"><Check aria-hidden="true" />{submitting ? "Submitting..." : editState.submitLabel}</button>
          <button type="button" disabled={waitingForFirstSave} onClick={downloadPdf} className="measurement-action bp-ui-action"><Download aria-hidden="true" />View PDF</button>
          {(waitingForFirstSave || property?.measurement_editing_available === false)
            ? <button type="button" disabled className="measurement-action bp-ui-action"><FilePlus2 aria-hidden="true" />Create Quote from Sizes</button>
            : <Link to={`/quotations/new?customer=${property.customer}&property=${property.id}${measurementId ? `&measurement=${measurementId}` : ""}`} className="measurement-action"><FilePlus2 aria-hidden="true" />Create Quote from Sizes</Link>}
        </div>
      ) : (
        <p className="text-sm text-slate-600">Step 1: Tap any room below to add it, then enter wall length and height.</p>
      )}
    </header>
    <MeasurementStepBar step={step} />
    {savedTotals}

    {!areas.length ? (
      <section className="rounded-2xl border border-slate-200 bg-[var(--bp-card,#fff)] p-5 shadow-sm sm:p-6">
        <h2 className="text-lg font-extrabold bp-ui-section-heading">Start by adding a room or exterior area</h2>
        <p className="mt-1 text-sm text-slate-500">Pick a common room below to jump straight into measuring, or add a custom room.</p>
        <div className="mt-4 flex flex-wrap gap-2">
          {QUICK_ROOM_PRESETS.map((preset) => (
            <button
              key={preset.name}
              type="button"
              disabled={submitting || !!pendingRoomName || editState.readOnly}
              onClick={() => quickAddRoom(preset)}
              className="inline-flex min-h-11 items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3.5 text-sm font-semibold text-slate-800 hover:border-[var(--bp-brand,#EA580C)] hover:bg-orange-50 hover:text-[var(--bp-brand-dark,#C2410C)] disabled:opacity-50 bp-ui-action"
            >
              <Plus className="h-4 w-4 text-[var(--bp-brand,#EA580C)]" />
              {preset.name}
            </button>
          ))}
          <button
            type="button"
            disabled={!!pendingRoomName || editState.readOnly}
            onClick={() => openArea()}
            className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-[var(--bp-brand,#EA580C)] px-4 text-sm font-bold text-white disabled:opacity-50 bp-ui-action"
          >
            <Plus className="h-4 w-4" /> Custom room
          </button>
        </div>
      </section>
    ) : (
      <>
        <section className="md:hidden">
          {totals.surfaces > 0 && (
            <nav className="grid grid-cols-2 rounded-xl bg-slate-200/70 p-1" aria-label="Calculation view">
              {[["rooms", "Rooms"], ["summary", "All Totals"]].map(([key, label]) => <button key={key} type="button" onClick={() => setMobileTab(key)} aria-pressed={mobileTab === key} className={(`min-h-10 rounded-lg text-xs font-bold ${mobileTab === key ? "bg-[var(--bp-brand,#EA580C)] text-white shadow-sm" : "text-slate-600"}`) + " bp-ui-action"}>{label}</button>)}
            </nav>
          )}
          {mobileTab === "rooms" || totals.surfaces === 0 ? <div className="mt-4 space-y-2.5">
            <div className="flex items-center justify-between"><h2 className="text-base font-extrabold bp-ui-section-heading">Rooms & areas</h2><span className="text-xs text-slate-500">Tap a room to measure</span></div>
            {areas.map((area) => {
              const summary = summaries.get(String(area.id)) || { groups: [], surfaceCount: 0, deductions: 0, net: 0 };
              return <article key={area.id} className="relative rounded-2xl border border-slate-200 bg-[var(--bp-card,#fff)] shadow-sm">
                <div className="measurement-area-mobile-row">
                  <button type="button" onClick={() => editArea(area)} className="flex min-h-[70px] w-full items-center gap-3 p-3 text-left bp-ui-action">
                    <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-orange-50 text-[var(--bp-brand,#EA580C)]"><Layers3 className="h-5 w-5" /></span>
                    <span className="min-w-0 flex-1"><strong className="block truncate text-sm">{area.name}</strong><small className="mt-1 block text-xs text-slate-500">{summary.surfaceCount ? `${summary.surfaceCount} surfaces · ${summary.deductions} deductions` : "Tap to add walls & ceiling"}</small></span>
                    <span className="shrink-0 text-right text-xs font-extrabold">{summary.surfaceCount > 0 ? areaText(summary.net) : "Measure"}<ChevronRight className="ml-auto mt-1 h-4 w-4 text-slate-400" /></span>
                  </button>
                  <AreaActions area={area} viewArea={viewArea} editArea={editArea} deleteArea={deleteArea} readOnly={editState.readOnly} />
                </div>
              </article>;
            })}
          </div> : <RoomTotalsTable data={roomTable} />}
        </section>

        <section className="hidden rounded-2xl border border-slate-200 bg-[var(--bp-card,#fff)] p-4 shadow-sm sm:p-6 md:block">
          <div className="flex items-center justify-between gap-3">
            <div><h2 className="text-lg font-extrabold bp-ui-section-heading">Rooms & areas</h2><p className="text-xs text-slate-500">Click any room to measure surfaces or deduct windows and doors.</p></div>
            <button disabled={!!pendingRoomName || editState.readOnly} onClick={() => openArea()} className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-[var(--bp-brand,#EA580C)] px-4 font-bold text-white disabled:opacity-50 bp-ui-action"><Plus className="h-4 w-4" />Add Room</button>
          </div>
          <div className="measurement-area-cards mt-4 grid gap-3 md:grid-cols-2 lg:grid-cols-4">
            {areas.map((area) => {
              const summary = summaries.get(String(area.id)) || { surfaceCount: 0, deductions: 0, net: 0 };
              return <article key={area.id} className="measurement-area-card group rounded-xl border border-slate-200 bg-[var(--bp-card,#fff)] p-3 transition hover:border-[var(--bp-brand,#EA580C)] hover:shadow-md">
                <button onClick={() => editArea(area)} className="flex w-full min-w-0 items-center gap-3 text-left bp-ui-action">
                  <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-orange-50 text-[var(--bp-brand,#EA580C)]"><Layers3 className="h-5 w-5" /></span>
                  <span className="min-w-0 flex-1">
                    <span className="flex items-center gap-2 font-extrabold"><span className="min-w-0 break-words">{area.name}</span>{summary.surfaceCount > 0 && <Check className="h-4 w-4 shrink-0 rounded-full bg-emerald-600 p-0.5 text-white" />}</span>
                    <span className="mt-0.5 block text-xs text-slate-500">{summary.surfaceCount ? `${summary.surfaceCount} Surfaces · ${summary.deductions} Deductions` : "Click to measure"}</span>
                    {summary.surfaceCount > 0 && <b className="mt-1 block text-sm">{areaText(summary.net)}</b>}
                  </span>
                  <ChevronRight className="h-5 w-5 shrink-0 text-slate-400" />
                </button>
                <AreaActions area={area} viewArea={viewArea} editArea={editArea} deleteArea={deleteArea} readOnly={editState.readOnly} />
              </article>;
            })}
          </div>
        </section>

        {totals.surfaces > 0 && <div className="hidden md:block"><RoomTotalsTable data={roomTable} /></div>}
        <div className="fixed inset-x-0 bottom-0 z-40 border-t border-slate-200 bg-[var(--bp-card,#fff)] px-4 py-3 shadow-[0_-8px_25px_rgba(15,23,42,.10)] md:hidden"><button type="button" disabled={!!pendingRoomName || editState.readOnly} onClick={() => openArea()} className="flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-[var(--bp-brand,#EA580C)] text-sm font-bold text-white disabled:opacity-50 bp-ui-action"><Plus className="h-4 w-4" />Add Another Room</button></div>
      </>
    )}
  </div>;
}

function RoomTotalsTable({ data }) {
  return <section className="mt-5 overflow-hidden rounded-2xl border border-[#e1e7ef] bg-white shadow-sm">
    <h2 className="px-4 py-4 text-base font-extrabold bp-ui-section-heading">All room measurements</h2>
    {data.rows.length ? <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Measurements for all rooms and surfaces">
      <table data-mobile-table="keep" className="w-full text-left text-xs sm:text-sm">
        <caption className="sr-only">Rooms, balconies and other areas with measured surfaces only. Values in square feet. Opening columns show measured opening areas for reference; they are already included in the surface adjustments.</caption>
        <thead className="bg-[#f5f8fc]"><tr><th scope="col" className="p-3">Room / area</th>{data.columns.map((column) => <th key={column.key} scope="col" className="whitespace-nowrap p-3 text-right">{column.label}</th>)}<th scope="col" className="whitespace-nowrap p-3 text-right">Net area</th></tr></thead>
        <tbody className="divide-y">{data.rows.map((row) => <tr key={row.id}><th scope="row" className="p-3 font-semibold">{row.name}</th>{data.columns.map((column) => <td key={column.key} className="whitespace-nowrap p-3 text-right tabular-nums">{column.key in row.values ? areaText(row.values[column.key]) : "—"}</td>)}<td className="whitespace-nowrap p-3 text-right font-bold tabular-nums">{areaText(row.net)}</td></tr>)}</tbody>
        <tfoot className="border-t bg-[#eaf4f8] font-bold"><tr><th scope="row" className="p-3">All rooms total</th>{data.columns.map((column) => <td key={column.key} className="whitespace-nowrap p-3 text-right tabular-nums">{areaText(data.totals[column.key])}</td>)}<td className="whitespace-nowrap p-3 text-right tabular-nums">{areaText(data.net)}</td></tr></tfoot>
      </table>
    </div> : <p className="px-4 pb-4 text-sm text-slate-500">No measurements saved.</p>}
  </section>;
}

function AreaDetail({ area, areas = [], summaries, property, record, groups, summary, tab, setTab, back, selectArea, addRoom, editRoom, editSurface, deleteSurface, addDeduction, editDeduction, deleteDeduction, surfaceTypes, saveSurfaceBatch, saving, unit, multiplier }) {
  const editState = measurementEditState(property, record);
  const adjustments = groups.flatMap((group) => [
    ...group.deductions.map((item) => ({ ...item, targetLabel: group.label })),
    ...group.additions.map((item) => ({ ...item, targetLabel: group.label })),
  ]);
  return <div className="space-y-3">
    <header className="measurement-header !p-4 sm:!p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button type="button" onClick={back} className="measurement-back !min-h-10 bp-ui-action"><ArrowLeft aria-hidden="true" />All rooms</button>
        <div className="flex items-center gap-2">
          <StatusBadge status={editState.status} tone={editState.tone} />
          {!area.legacy && (
            <button type="button" disabled={editState.readOnly} onClick={editRoom} className="inline-flex min-h-10 items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 text-xs font-bold text-slate-700 hover:border-[var(--bp-brand,#EA580C)] disabled:opacity-50 bp-ui-action">
              <Pencil className="h-3.5 w-3.5" aria-hidden="true" />Rename
            </button>
          )}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-2xl font-extrabold bp-ui-page-title">{area.name}</h1>
          <p className="mt-0.5 truncate text-xs text-slate-500">{[property?.name || property?.property_type, record?.reference_no].filter(Boolean).join(" · ")}</p>
        </div>
        <div className="flex shrink-0 items-center gap-2 rounded-xl bg-[var(--bp-brand,#EA580C)] px-3.5 py-2 text-white">
          <Ruler className="h-4 w-4 shrink-0" aria-hidden="true" />
          <div className="text-right">
            <span className="block text-[10px] font-semibold leading-tight opacity-90">Room area</span>
            <strong className="text-base font-extrabold tabular-nums leading-tight">{areaText(summary.net)}</strong>
          </div>
        </div>
      </div>

      {areas.length > 0 && (
        <nav aria-label="Switch room" className="flex flex-nowrap items-center gap-2 overflow-x-auto pb-1">
          {areas.map((roomItem) => {
            const activeRoom = String(roomItem.id) === String(area.id);
            const roomSummary = summaries?.get(String(roomItem.id));
            return (
              <button
                key={roomItem.id}
                type="button"
                onClick={() => selectArea?.(roomItem)}
                aria-current={activeRoom ? "page" : undefined}
                className={`inline-flex min-h-10 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-xl border px-3 text-xs font-bold bp-ui-action ${
                  activeRoom
                    ? "border-[var(--bp-brand,#EA580C)] bg-orange-50 text-[var(--bp-brand-dark,#C2410C)]"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:border-[var(--bp-brand,#EA580C)]"
                }`}
              >
                <span>{roomItem.name}</span>
                {roomSummary?.surfaceCount > 0 && (
                  <span className="rounded-md bg-white/90 px-1.5 py-0.5 text-[10px] font-extrabold tabular-nums text-slate-600">
                    {Math.round(roomSummary.net)}
                  </span>
                )}
              </button>
            );
          })}
          {!editState.readOnly && addRoom && (
            <button
              type="button"
              onClick={addRoom}
              className="inline-flex min-h-10 shrink-0 items-center gap-1 whitespace-nowrap rounded-xl border border-dashed border-slate-300 bg-white px-3 text-xs font-bold text-slate-600 hover:border-[var(--bp-brand,#EA580C)] hover:text-[var(--bp-brand-dark,#C2410C)] bp-ui-action"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />Room
            </button>
          )}
        </nav>
      )}

      <nav className="measurement-tabs" aria-label="Room measurement view">
        {[["surfaces", "Surfaces", Layers3], ["deductions", "Openings", Plus], ["summary", "Summary", Ruler]].map(([key, label, Icon]) =>
          <button key={key} type="button" onClick={() => setTab(key)} aria-pressed={tab === key} className="bp-ui-action"><Icon aria-hidden="true" /><span>{label}</span></button>)}
      </nav>
    </header>
    {tab === "surfaces" && <fieldset disabled={editState.readOnly} className="contents"><SurfaceTab groups={groups} editSurface={editSurface} deleteSurface={deleteSurface} addDeduction={addDeduction} surfaceTypes={surfaceTypes} saveBatch={saveSurfaceBatch} saving={saving} unit={unit} multiplier={multiplier} /></fieldset>}
    {tab === "deductions" && <fieldset disabled={editState.readOnly} className="contents"><DeductionTab groups={groups} deductions={adjustments} addDeduction={addDeduction} editDeduction={editDeduction} deleteDeduction={deleteDeduction} /></fieldset>}
    {tab === "summary" && <SummaryTab groups={groups} summary={summary} deductions={adjustments} />}
  </div>;
}

function SurfaceTab({ groups, editSurface, deleteSurface, addDeduction, surfaceTypes, saveBatch, saving, unit, multiplier }) {
  const catalog = [...new Set([...SURFACE_TYPES.filter(([key]) => key !== "OTHER").map(([, label]) => label), "Texture Walls", ...surfaceTypes.map((item) => item.name)])];
  const [selected, setSelected] = useState("");
  const [surfaceSearch, setSurfaceSearch] = useState("");
  const [surfaceMenuOpen, setSurfaceMenuOpen] = useState(false);
  const [rows, setRows] = useState([]);
  const [saveForFuture, setSaveForFuture] = useState(false);
  const [editorRequest, setEditorRequest] = useState(0);
  const editorRef = useRef(null);
  useEffect(() => {
    if (!selected || !editorRequest) return;
    editorRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [editorRequest, selected]);
  const known = catalog.some((name) => name.toLowerCase() === selected.trim().toLowerCase());
  const filteredSurfaces = catalog.filter((name) => name.toLowerCase().includes(surfaceSearch.trim().toLowerCase()));
  const choose = (value) => {
    setSelected(value);
    setSurfaceSearch("");
    setSurfaceMenuOpen(false);
    const count = groups.find((group) => group.label.toLowerCase() === value.toLowerCase())?.surfaces.length || 0;
    setRows(value ? [{ name: `${value} ${count + 1}`, length: "", breadth: "", quantity: 1 }] : []);
    setSaveForFuture(false);
    if (value) setEditorRequest((current) => current + 1);
  };
  const updateRow = (index, key, value) => setRows((current) => current.map((row, rowIndex) => rowIndex === index ? { ...row, [key]: value } : row));
  const addRow = () => setRows((current) => {
    const prevBreadth = current[current.length - 1]?.breadth || "";
    const countOffset = groups.find((group) => group.label.toLowerCase() === selected.toLowerCase())?.surfaces.length || 0;
    return [...current, { name: `${selected} ${current.length + countOffset + 1}`, length: "", breadth: prevBreadth, quantity: 1 }];
  });
  const syncHeight = () => {
    const firstBreadth = rows[0]?.breadth;
    if (!firstBreadth) return;
    setRows((current) => current.map((row) => ({ ...row, breadth: firstBreadth })));
  };
  const total = rows.reduce((sum, row) => sum + number(row.length) * number(row.breadth) * Math.max(1, number(row.quantity)) * multiplier, 0);
  const submit = async () => { if (await saveBatch(selected, rows, saveForFuture)) { setSelected(""); setSurfaceSearch(""); setRows([]); } };
  return <section className="flex flex-col rounded-2xl border border-slate-200 bg-[var(--bp-card,#fff)] p-3.5 shadow-sm sm:p-5">
    <div className="flex flex-nowrap items-center gap-2 overflow-x-auto pb-1" role="region" aria-label="Surface types">
      {QUICK_SURFACE_PILLS.map((name) => {
        const active = selected.toLowerCase() === name.toLowerCase();
        return (
          <button
            key={name}
            type="button"
            onClick={() => choose(name)}
            className={`inline-flex min-h-11 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-xl border px-3.5 text-sm font-semibold bp-ui-action ${
              active
                ? "border-[var(--bp-brand,#EA580C)] bg-[var(--bp-brand,#EA580C)] text-white"
                : "border-slate-200 bg-slate-50 text-slate-800 hover:border-[var(--bp-brand,#EA580C)] hover:bg-orange-50 hover:text-[var(--bp-brand-dark,#C2410C)]"
            }`}
          >
            <Plus className="h-4 w-4 shrink-0" />{name}
          </button>
        );
      })}
      <button
        type="button"
        onClick={() => setSurfaceMenuOpen((open) => !open)}
        aria-expanded={surfaceMenuOpen}
        className="inline-flex min-h-11 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-xl border border-slate-300 bg-white px-3.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 bp-ui-action"
      >
        <Search className="h-4 w-4 shrink-0" /> More
      </button>
    </div>
    {surfaceMenuOpen && (
      <div className="relative mt-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
        <div className="relative measurement-surface-search">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            value={surfaceSearch}
            onChange={(event) => setSurfaceSearch(event.target.value)}
            placeholder="Type surface name (e.g. Door, Grill, Texture)"
            aria-label="Search or add custom surface"
            className={(`${inputClass} pl-10`) + " bp-ui-control"}
          />
        </div>
        <div className="mt-2 flex max-h-48 flex-wrap gap-1.5 overflow-y-auto">
          {filteredSurfaces.map((name) => (
            <button key={name} type="button" onClick={() => choose(name)} className="min-h-10 rounded-lg border border-slate-200 bg-white px-3 text-xs font-semibold text-slate-700 hover:border-[var(--bp-brand,#EA580C)] bp-ui-action">{name}</button>
          ))}
          {surfaceSearch.trim() && !catalog.some((name) => name.toLowerCase() === surfaceSearch.trim().toLowerCase()) && (
            <button type="button" onClick={() => choose(surfaceSearch.trim())} className="min-h-10 rounded-lg bg-[var(--bp-brand,#EA580C)] px-3 text-xs font-bold text-white bp-ui-action">+ Use "{surfaceSearch.trim()}"</button>
          )}
        </div>
      </div>
    )}
    {selected && <div ref={editorRef} className="mt-4 scroll-mt-4 rounded-xl border border-orange-200 bg-orange-50/40 p-3 sm:p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <h3 className="font-extrabold">Measure {selected}</h3>
          <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-bold text-[var(--bp-brand-dark,#C2410C)]">Auto-keeps H</span>
        </div>
        <button type="button" onClick={() => { setSelected(""); setRows([]); }} className="min-h-9 rounded-lg px-2 text-xs font-semibold text-slate-500 hover:bg-white">Cancel</button>
      </div>
      {rows.length > 0 && (
        <div className="mt-3 grid grid-cols-[1fr_1fr_0.65fr_40px] gap-2 border-b border-orange-200/70 px-1 pb-1.5 text-[11px] font-extrabold uppercase tracking-wide text-slate-500">
          <span className="whitespace-nowrap">L ({unit})</span>
          <span className="whitespace-nowrap">H / W ({unit})</span>
          <span className="whitespace-nowrap">Qty</span>
          <span aria-hidden="true" />
        </div>
      )}
      <div className="mt-2 space-y-2">
        {rows.map((row, index) => {
          const rowArea = number(row.length) * number(row.breadth) * Math.max(1, number(row.quantity)) * multiplier;
          return (
            <div key={index} className="rounded-xl border border-slate-200 bg-white p-2.5 sm:p-3">
              <div className="mb-1.5 flex items-center justify-between gap-2">
                <input value={row.name} onChange={(event) => updateRow(index, "name", event.target.value)} placeholder="Name" aria-label="Surface name" className="min-h-8 min-w-0 flex-1 border-0 bg-transparent px-1 text-xs font-bold text-slate-800 outline-none focus:border-b focus:border-[var(--bp-brand,#EA580C)]" />
                <span className="shrink-0 text-xs font-extrabold tabular-nums text-[var(--bp-brand-dark,#C2410C)]">= {areaText(rowArea)}</span>
              </div>
              <div className="grid grid-cols-[1fr_1fr_0.65fr_40px] items-center gap-2">
                <input type="number" inputMode="decimal" min="0.01" step="0.01" value={row.length} onChange={(event) => updateRow(index, "length", event.target.value)} placeholder="L" aria-label={`Length in ${unit}`} className="h-11 min-w-0 rounded-lg border border-slate-300 bg-white px-2 text-center text-sm font-bold tabular-nums outline-none focus:border-[var(--bp-brand,#EA580C)] focus:ring-2 focus:ring-orange-100 bp-ui-control sm:text-base" />
                <input type="number" inputMode="decimal" min="0.01" step="0.01" value={row.breadth} onChange={(event) => updateRow(index, "breadth", event.target.value)} placeholder="H" aria-label={`Width or height in ${unit}`} className="h-11 min-w-0 rounded-lg border border-slate-300 bg-white px-2 text-center text-sm font-bold tabular-nums outline-none focus:border-[var(--bp-brand,#EA580C)] focus:ring-2 focus:ring-orange-100 bp-ui-control sm:text-base" />
                <input type="number" inputMode="numeric" min="1" value={row.quantity} onChange={(event) => updateRow(index, "quantity", event.target.value)} placeholder="1" aria-label="Quantity" className="h-11 min-w-0 rounded-lg border border-slate-300 bg-white px-2 text-center text-sm font-bold tabular-nums outline-none focus:border-[var(--bp-brand,#EA580C)] focus:ring-2 focus:ring-orange-100 bp-ui-control sm:text-base" />
                <button type="button" onClick={() => setRows((current) => current.filter((_, rowIndex) => rowIndex !== index))} className="grid h-11 w-10 place-items-center rounded-lg border border-red-200 text-red-600 hover:bg-red-50 bp-ui-icon-action" aria-label={`Delete ${row.name || "surface"}`}><Trash2 className="h-4 w-4" /></button>
              </div>
            </div>
          );
        })}
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" onClick={addRow} className="inline-flex min-h-11 flex-1 items-center justify-center gap-2 rounded-lg border border-dashed border-[var(--bp-brand,#EA580C)] bg-white px-3 text-sm font-bold text-[var(--bp-brand-dark,#C2410C)] sm:flex-none bp-ui-action"><Plus className="h-4 w-4" />Add another {selected}</button>
        {rows.length > 1 && rows[0]?.breadth && (
          <button type="button" onClick={syncHeight} className="inline-flex min-h-11 items-center justify-center rounded-lg border border-slate-300 bg-white px-3 text-xs font-bold text-slate-700 hover:border-[var(--bp-brand,#EA580C)] bp-ui-action">Apply H1 to all</button>
        )}
      </div>
      {!known && <label className="mt-3 flex items-center gap-2 rounded-lg bg-white p-3 text-sm font-semibold"><input type="checkbox" checked={saveForFuture} onChange={(event) => setSaveForFuture(event.target.checked)} />Save "{selected}" for future measurements</label>}
      <div className="mt-4 flex items-center justify-between gap-3 rounded-xl bg-white p-3"><div><small className="block text-slate-500">{selected} area</small><b className="text-xl text-[var(--bp-brand-dark,#C2410C)]">{areaText(total)}</b></div><button type="button" disabled={saving || !rows.length} onClick={submit} className="min-h-12 rounded-xl bg-[var(--bp-brand,#EA580C)] px-5 font-bold text-white disabled:opacity-40 bp-ui-action">{saving ? "Saving..." : `Save ${selected}`}</button></div>
    </div>}
    <h3 className="mt-6 font-extrabold">Saved in this room</h3>
    <div className="mt-4 grid gap-4 lg:grid-cols-2">
      {groups.filter((group) => group.surfaces.length > 0).map((group) => <article key={group.key} className="overflow-hidden rounded-xl border border-slate-200">
        <header className="flex flex-wrap items-center justify-between gap-2 bg-slate-50 px-4 py-3">
          <div><h3 className="font-extrabold uppercase tracking-wide">{group.label}</h3><p className="text-xs text-slate-500">{group.surfaces.length} measurement{group.surfaces.length === 1 ? "" : "s"}{group.deduction > 0 ? ` · -${group.deduction.toFixed(0)} deducted` : ""}</p></div>
          <div className="flex flex-wrap items-center gap-1.5">
            {addDeduction && <button type="button" onClick={() => addDeduction(group)} className="min-h-10 rounded-lg border border-orange-200 bg-orange-50 px-3 py-1.5 text-xs font-bold text-[var(--bp-brand-dark,#C2410C)] bp-ui-action">− Deduct door / window</button>}
            <button type="button" onClick={() => choose(group.label)} className="min-h-10 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-bold text-slate-800 bp-ui-action"><Plus className="mr-1 inline h-3.5 w-3.5" />Add</button>
          </div>
        </header>
        <div className="divide-y divide-slate-200">
          {group.surfaces.map((surface) => <div key={surface.id} className="measurement-surface-row">
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-orange-50 text-[var(--bp-brand,#EA580C)]"><Layers3 className="h-5 w-5" /></span>
            <div className="min-w-0 flex-1"><b className="measurement-surface-name">{surface.name}</b><p className="text-xs text-slate-500">{surface.length} x {surface.breadth} x {surface.quantity}</p></div>
            <b className="shrink-0 text-sm">{areaText(surface.gross_area)}</b>
            <div className="measurement-surface-actions"><button type="button" aria-label={`Edit ${surface.name}`} onClick={() => editSurface(surface)} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 bp-ui-icon-action"><Pencil className="h-4 w-4" /></button>
            <button type="button" aria-label={`Delete ${surface.name}`} onClick={() => deleteSurface(surface)} className="rounded-lg p-2 text-red-500 hover:bg-red-50 bp-ui-icon-action"><Trash2 className="h-4 w-4" /></button></div>
          </div>)}
        </div>
        <footer className="flex justify-between bg-orange-50/60 px-4 py-3 text-sm"><span>Net {group.label}</span><b>{areaText(group.net)}</b></footer>
      </article>)}
      {!groups.length && <div className="rounded-xl border border-dashed p-8 text-center text-sm text-slate-500 lg:col-span-2">Pick any surface button above (like Wall or Ceiling) to save your first measurement.</div>}
    </div>
  </section>;
}

function DeductionTab({ groups, deductions, addDeduction, editDeduction, deleteDeduction }) {
  return <section className="rounded-2xl border border-slate-200 bg-[var(--bp-card,#fff)] p-4 shadow-sm sm:p-6">
    <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between"><div><h2 className="text-lg font-extrabold bp-ui-section-heading">Doors, Windows &amp; Deductions</h2></div><button disabled={!groups.length} onClick={() => addDeduction(groups[0])} className="inline-flex min-h-11 w-full shrink-0 items-center justify-center gap-2 rounded-xl bg-[var(--bp-brand,#EA580C)] px-4 font-bold text-white disabled:opacity-40 sm:w-auto bp-ui-action"><Plus className="h-4 w-4" />Add deduction / addition</button></div>
    <div className="mt-4 grid gap-3 lg:grid-cols-2">
      {deductions.map((item) => <article key={item.id} className="rounded-xl border border-slate-200 p-4">
        <div className="flex items-start gap-3"><span className={`grid h-10 w-10 shrink-0 place-items-center rounded-lg font-extrabold ${item.effect === "ADD" ? "bg-emerald-50 text-emerald-700" : "bg-orange-50 text-[var(--bp-brand,#EA580C)]"}`}>{item.effect === "ADD" ? "+" : "-"}</span><div className="min-w-0 flex-1"><b>{item.name || item.opening_type.replaceAll("_", " ")}</b><p className="mt-1 text-xs text-slate-500">{item.width} x {item.height} x {item.quantity}</p><p className="mt-1 text-xs font-semibold text-[var(--bp-brand-dark,#C2410C)]">{item.effect === "ADD" ? "Add to" : "Deduct from"}: {item.targetLabel}</p></div><b className={`text-sm ${item.effect === "ADD" ? "text-emerald-700" : "text-orange-700"}`}>{item.effect === "ADD" ? "+" : "-"}{areaText(item.effect === "ADD" ? item.area : item.effective_deduction)}</b></div>
        <div className="mt-3 flex justify-end gap-2 border-t pt-3"><button onClick={() => editDeduction(item)} className="inline-flex items-center gap-1 rounded-lg border px-3 py-2 text-xs font-bold bp-ui-action"><Pencil className="h-3.5 w-3.5" />Edit</button><button onClick={() => deleteDeduction(item)} className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-3 py-2 text-xs font-bold text-red-600 bp-ui-action"><Trash2 className="h-3.5 w-3.5" />Delete</button></div>
      </article>)}
      {!deductions.length && <div className="rounded-xl border border-dashed p-10 text-center text-slate-500 lg:col-span-2">No doors, windows, or openings deducted yet.</div>}
    </div>
  </section>;
}

function SummaryTab({ groups, summary, deductions }) {
  return <div className="space-y-4">
    <section className="grid grid-cols-2 gap-2 sm:gap-4"><SummaryStat tone="blue" label="Total gross area" value={summary.gross} />{summary.deductionArea > 0 && <SummaryStat tone="orange" label="Total deductions" value={summary.deductionArea} />}{summary.additionArea > 0 && <SummaryStat tone="blue" label="Total additions" value={summary.additionArea} />}<SummaryStat tone="green" label="Net area" value={summary.net} /></section>
    <section className="rounded-2xl border border-[#e1e7ef] bg-white p-4 shadow-sm sm:p-6"><h2 className="font-extrabold bp-ui-section-heading">Surface-wise details</h2>
      <div className="mt-3 space-y-2">{groups.map((group) => <div key={group.key} className="grid grid-cols-[1.4fr_repeat(3,1fr)] gap-2 rounded-lg border p-3 text-right text-xs sm:text-sm"><b className="text-left">{group.label}</b><span><small className="block text-slate-400">Gross</small>{group.gross.toFixed(0)}</span><span><small className="block text-slate-400">Deduction</small>{group.deduction.toFixed(0)}</span><b><small className="block font-normal text-slate-400">Net</small>{group.net.toFixed(0)}</b></div>)}</div>
    </section>
    {deductions.length > 0 && <section className="rounded-2xl border border-[#e1e7ef] bg-white p-4 shadow-sm sm:p-6"><h2 className="font-extrabold bp-ui-section-heading">Deduction / addition details</h2><div className="mt-3 space-y-2">{deductions.map((item) => <div key={item.id} className="grid grid-cols-[1.2fr_1fr_.5fr_1fr] gap-2 rounded-lg bg-[#f5f8fc] p-3 text-xs sm:text-sm"><b>{item.name || item.opening_type}</b><span>{item.width} x {item.height}</span><span>Qty {item.quantity}</span><span className={`text-right font-bold ${item.effect === "ADD" ? "text-emerald-700" : "text-orange-700"}`}>{item.effect === "ADD" ? "+" : "-"}{areaText(item.effect === "ADD" ? item.area : item.effective_deduction)}</span></div>)}</div></section>}
  </div>;
}

function SummaryStat({ tone, label, value }) {
  const colors = { blue: "border-blue-100 bg-blue-50 text-blue-800", orange: "border-orange-100 bg-orange-50 text-orange-700", green: "border-emerald-100 bg-emerald-50 text-emerald-700" };
  return <div className={`rounded-xl border p-3 text-center sm:p-5 ${colors[tone]}`}><p className="text-[10px] font-bold uppercase leading-tight sm:text-xs">{label}</p><b className="mt-2 block text-lg sm:text-2xl">{number(value).toFixed(0)}</b><small>sq.ft</small></div>;
}

function AreaViewDialog({ area, summary, close, edit, readOnly = false }) {
  const groups = summary?.groups || [];
  const [openGroups, setOpenGroups] = useState(() => new Set());
  const toggleGroup = (key) => setOpenGroups((current) => {
    const next = new Set(current);
    if (next.has(key)) next.delete(key);
    else next.add(key);
    return next;
  });
  return <DialogShell title={area.name} close={close}>
    <div className="space-y-4 p-4 sm:p-6">
      <div className="grid grid-cols-3 gap-2">
        <SummaryStat tone="blue" label="Gross area" value={summary?.gross || 0} />
        {summary?.deductionArea > 0 && <SummaryStat tone="orange" label="Deductions" value={summary.deductionArea} />}
        <SummaryStat tone="green" label="Net area" value={summary?.net || 0} />
      </div>
      <div className="space-y-3">
        {groups.map((group) => {
          const open = openGroups.has(group.key);
          return <section key={group.key} className="overflow-hidden rounded-xl border border-[#e1e7ef]">
            <button type="button" onClick={() => toggleGroup(group.key)} aria-expanded={open} className="flex w-full items-center justify-between gap-3 bg-[#f5f8fc] px-4 py-3 text-left bp-ui-action">
              <span className="min-w-0 flex-1"><b>{group.label}</b><span className="block text-xs text-slate-500">{group.surfaces.length} measurement{group.surfaces.length === 1 ? "" : "s"}</span></span>
              <b className="shrink-0">{areaText(group.net)}</b>
              <ChevronRight className={`h-5 w-5 shrink-0 text-slate-500 transition-transform ${open ? "rotate-90" : ""}`} />
            </button>
            {open && <>
              <div className="divide-y">{group.surfaces.map((surface) => <div key={surface.id} className="grid grid-cols-[1fr_auto] gap-3 px-4 py-3 text-sm"><span><b className="block">{surface.name}</b><small className="text-slate-500">{surface.length} x {surface.breadth} x {surface.quantity}</small></span><b>{areaText(surface.gross_area)}</b></div>)}</div>
              {(group.deduction > 0 || group.addition > 0) && <footer className="grid grid-cols-3 gap-2 border-t bg-white px-4 py-3 text-center text-xs"><span>Gross<b className="block">{group.gross.toFixed(0)}</b></span><span>Deduct / Add<b className="block">-{group.deduction.toFixed(0)} / +{group.addition.toFixed(0)}</b></span><span>Net<b className="block">{group.net.toFixed(0)}</b></span></footer>}
            </>}
          </section>;
        })}
        {!groups.length && <p className="rounded-xl border border-dashed p-8 text-center text-sm text-slate-500">No measurements saved for this room.</p>}
      </div>
      <button onClick={edit} className="min-h-12 w-full rounded-xl bg-[var(--bp-brand,#EA580C)] font-bold text-white bp-ui-action">{readOnly ? <Eye className="mr-2 inline h-4 w-4" /> : <Pencil className="mr-2 inline h-4 w-4" />}{readOnly ? "View Measurements" : "Measure / Edit Room"}</button>
    </div>
  </DialogShell>;
}

const inputClass = "mt-1.5 h-12 w-full rounded-lg border border-slate-300 bg-white px-3 text-base outline-none focus:border-[var(--bp-brand,#EA580C)] focus:ring-2 focus:ring-orange-100";
function DialogShell({ title, close, children }) {
  return <div className="fixed inset-0 z-[70] flex items-end justify-center bg-slate-950/55 sm:items-center sm:p-5" onMouseDown={close}>
    <section role="dialog" aria-modal="true" aria-label={title} onMouseDown={(event) => event.stopPropagation()} className="max-h-[94vh] w-full overflow-y-auto overscroll-contain rounded-t-2xl bg-[var(--bp-card,#fff)] pb-[max(12px,env(safe-area-inset-bottom))] shadow-2xl sm:max-w-2xl sm:rounded-2xl sm:pb-0">
      <header className="sticky top-0 z-10 flex items-center justify-between border-b bg-[var(--bp-card,#fff)] px-4 py-4 sm:px-6"><h2 className="text-xl font-extrabold bp-ui-section-heading">{title}</h2><button type="button" onClick={close} aria-label="Close dialog" className="rounded-lg p-2 hover:bg-slate-100 bp-ui-icon-action"><X className="h-5 w-5" /></button></header>
      {children}
    </section>
  </div>;
}
function AreaDialog({ draft, setDraft, editing, save, quickAddRoom, pendingRoomName, close, saving, roomTypes }) {
  const update = (key, value) => setDraft((current) => ({ ...current, [key]: value }));
  const areaKind = draft.painting_area || "INTERIOR";
  return <DialogShell title={editing ? "Rename Room" : "Add Room"} close={close}><form onSubmit={save} className="space-y-4 p-4 sm:p-6">
    {!editing && (
      <div>
        <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Quick 1-tap room</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {QUICK_ROOM_PRESETS.map((preset) => (
            <button
              key={preset.name}
              type="button"
              disabled={saving || !!pendingRoomName}
              onClick={() => quickAddRoom(preset)}
              className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-3 text-xs font-semibold text-slate-800 hover:border-[var(--bp-brand,#EA580C)] hover:bg-orange-50 disabled:opacity-50 bp-ui-action"
            >
              <Plus className="h-3.5 w-3.5 text-[var(--bp-brand,#EA580C)]" />{preset.name}
            </button>
          ))}
        </div>
      </div>
    )}
    <div>
      <p className="text-sm font-bold">Area type</p>
      <div className="mt-1.5 grid grid-cols-3 gap-2">
        {ROOM_CATEGORIES.map(([value, label]) => (
          <button
            key={value}
            type="button"
            onClick={() => setDraft((current) => ({ ...current, painting_area: value, isCustom: true }))}
            className={`min-h-11 rounded-xl border px-3 text-xs font-bold bp-ui-action ${
              areaKind === value
                ? "border-[var(--bp-brand,#EA580C)] bg-orange-50 text-[var(--bp-brand-dark,#C2410C)]"
                : "border-slate-200 bg-white text-slate-600"
            }`}
          >
            {value === "OTHER" ? "Other" : label}
          </button>
        ))}
      </div>
    </div>
    <label className="block text-sm font-bold">Room / Area Name *
      <input
        required
        list="saved-room-type-names"
        value={draft.name}
        onChange={event => update("name", event.target.value)}
        placeholder="e.g. Dining Room, Kid's Bedroom, Compound Wall"
        className={(inputClass) + " bp-ui-control"}
      />
      <datalist id="saved-room-type-names">
        {roomTypes.map(type => <option key={type.id} value={type.name} />)}
      </datalist>
    </label>
    <button disabled={saving || !draft.name.trim()} className="min-h-12 w-full rounded-xl bg-[var(--bp-brand,#EA580C)] font-bold text-white disabled:opacity-50 bp-ui-action">{saving ? "Saving..." : editing ? "Save Room" : "Create & Start Measuring"}</button>
  </form></DialogShell>;
}

function SurfaceDialog({ draft, setDraft, save, close, saving, unit, liveArea, editing }) {
  const update = (key, value) => setDraft((current) => ({ ...current, [key]: value }));
  return <DialogShell title={editing ? "Edit Surface" : "Add Surface"} close={close}><form onSubmit={save} className="space-y-4 p-4 sm:p-6">
    <label className="block text-sm font-bold">Painting Area<select className={(inputClass) + " bp-ui-control"} aria-label="Surface Painting Area" value={draft.work_area || "INTERIOR"} onChange={event => update("work_area", event.target.value)}><option value="INTERIOR">Interior</option><option value="EXTERIOR">Exterior</option></select></label>
    <label className="block text-sm font-bold">Surface Type *<div className="relative mt-1.5"><Search className="pointer-events-none absolute left-3 top-1/2 z-10 h-4 w-4 -translate-y-1/2 text-slate-400" /><input required list="surface-types" value={draft.surfaceLabel} onChange={(event) => update("surfaceLabel", event.target.value)} placeholder="Search or enter a custom surface" className={(`${inputClass} !mt-0 pl-10 bp-control-leading-icon`) + " bp-ui-control"} /></div><datalist id="surface-types"><option value="Texture Walls" />{SURFACE_TYPES.filter(([key]) => key !== "OTHER").map(([, label]) => <option key={label} value={label} />)}</datalist></label>
    <label className="block text-sm font-bold">Label / Name *<input required value={draft.name} onChange={(event) => update("name", event.target.value)} placeholder="Wall 1" className={(inputClass) + " bp-ui-control"} /></label>
    <label className="block text-sm font-bold">Direct Area ({unit === "m" ? "sq. m." : "sq. ft."})<input aria-label="Direct Area" type="number" min="0" step="0.01" inputMode="decimal" value={draft.manual_area || ""} onChange={event => update("manual_area", event.target.value)} placeholder="Optional direct measured area" className={(inputClass) + " bp-ui-control"} /></label>
    <div className="grid grid-cols-2 gap-3"><label className="block text-sm font-bold">Length ({unit}) *<input required={!number(draft.manual_area)} type="number" inputMode="decimal" min="0.01" step="0.01" value={draft.length} onChange={(event) => update("length", event.target.value)} className={(inputClass) + " bp-ui-control"} /></label><label className="block text-sm font-bold">Height / Width ({unit}) *<input required={!number(draft.manual_area)} type="number" inputMode="decimal" min="0.01" step="0.01" value={draft.breadth} onChange={(event) => update("breadth", event.target.value)} className={(inputClass) + " bp-ui-control"} /></label></div>
    <label className="block text-sm font-bold">Count<input type="number" inputMode="numeric" min="1" step="1" value={draft.quantity} onChange={(event) => update("quantity", event.target.value)} className={(inputClass) + " bp-ui-control"} /></label>
    <div className="flex items-end justify-between rounded-xl bg-orange-50 p-4"><div><p className="text-xs font-bold uppercase text-[var(--bp-brand-dark,#C2410C)]">Calculated area</p><small>{draft.length || 0} x {draft.breadth || 0} x {draft.quantity || 1}</small></div><b className="text-xl text-[var(--bp-brand-dark,#C2410C)]">{areaText(liveArea)}</b></div>
    <button disabled={saving} className="min-h-12 w-full rounded-xl bg-[var(--bp-brand,#EA580C)] font-bold text-white disabled:opacity-50 bp-ui-action">{saving ? "Saving..." : "Save Surface"}</button>
  </form></DialogShell>;
}
const QUICK_DEDUCTION_SIZES = [
  { label: "Door 3×7", type: "Door", w: "3", h: "7" },
  { label: "Window 4×4", type: "Window", w: "4", h: "4" },
  { label: "Win 5×4", type: "Window", w: "5", h: "4" },
  { label: "Vent 2×2", type: "Vent", w: "2", h: "2" },
];

function DeductionDialog({ draft, setDraft, groups, save, close, saving, unit, liveArea, editing }) {
  const update = (key, value) => setDraft((current) => ({ ...current, [key]: value }));
  const targetGroups = groups.filter((group) => group.surfaces.length);
  const pickType = (type) => {
    setDraft((current) => ({
      ...current,
      type,
      name: !current.name || DEDUCTION_TYPES.includes(current.name) ? type : current.name,
    }));
  };
  const applyPresetSize = (preset) => {
    setDraft((current) => ({
      ...current,
      type: preset.type,
      width: preset.w,
      height: preset.h,
      name: !current.name || DEDUCTION_TYPES.includes(current.name) ? preset.type : current.name,
    }));
  };
  return <DialogShell title={editing ? "Edit Opening" : "Deduct / Add Opening"} close={close}><form onSubmit={save} className="space-y-3 p-4 sm:p-5">
    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
      <label className="block text-[11px] font-extrabold uppercase tracking-wide text-slate-500">Applies to *
        <select required value={draft.target} onChange={(event) => update("target", event.target.value)} className="mt-1 h-11 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-semibold outline-none focus:border-[var(--bp-brand,#EA580C)] bp-ui-control">
          <option value="">Select surface...</option>
          {targetGroups.map((group) => <option key={group.key} value={group.key}>{group.label} ({areaText(group.gross)})</option>)}
        </select>
      </label>
      <div>
        <span className="block text-[11px] font-extrabold uppercase tracking-wide text-slate-500">Mode</span>
        <div className="mt-1 grid grid-cols-2 gap-1 rounded-xl border border-slate-200 bg-slate-100 p-1">
          <button type="button" onClick={() => update("deduct", true)} aria-pressed={draft.deduct} className={`min-h-9 rounded-lg text-xs font-bold bp-ui-action ${draft.deduct ? "bg-[var(--bp-brand,#EA580C)] text-white" : "text-slate-600"}`}>− Deduct</button>
          <button type="button" onClick={() => update("deduct", false)} aria-pressed={!draft.deduct} className={`min-h-9 rounded-lg text-xs font-bold bp-ui-action ${!draft.deduct ? "bg-emerald-600 text-white" : "text-slate-600"}`}>+ Add</button>
        </div>
      </div>
    </div>

    <div>
      <span className="block text-[11px] font-extrabold uppercase tracking-wide text-slate-500">1-Tap Type</span>
      <div className="mt-1.5 flex flex-wrap gap-1.5">
        {DEDUCTION_TYPES.map((type) => (
          <button
            key={type}
            type="button"
            onClick={() => pickType(type)}
            aria-pressed={draft.type === type}
            className={`min-h-9 rounded-lg border px-2.5 text-xs font-bold bp-ui-action ${
              draft.type === type
                ? "border-[var(--bp-brand,#EA580C)] bg-orange-50 text-[var(--bp-brand-dark,#C2410C)]"
                : "border-slate-200 bg-white text-slate-700"
            }`}
          >
            {type}
          </button>
        ))}
      </div>
    </div>

    <div>
      <span className="block text-[11px] font-extrabold uppercase tracking-wide text-slate-500">Quick sizes (optional)</span>
      <div className="mt-1 flex flex-wrap gap-1.5">
        {QUICK_DEDUCTION_SIZES.map((preset) => (
          <button key={preset.label} type="button" onClick={() => applyPresetSize(preset)} className="min-h-8 rounded-lg border border-slate-200 bg-slate-50 px-2.5 text-xs font-semibold text-slate-700 hover:border-[var(--bp-brand,#EA580C)] hover:text-[var(--bp-brand-dark,#C2410C)] bp-ui-action">
            {preset.label}
          </button>
        ))}
      </div>
    </div>

    <div className="grid grid-cols-[1fr_1fr_0.7fr] items-end gap-2">
      <label className="min-w-0 text-[11px] font-extrabold uppercase tracking-wide text-slate-500">W ({unit}) *
        <input required type="number" inputMode="decimal" min="0.01" step="0.01" value={draft.width} onChange={(event) => update("width", event.target.value)} placeholder="0" className="mt-1 h-11 w-full rounded-lg border border-slate-300 bg-white px-2 text-center text-sm font-bold tabular-nums outline-none focus:border-[var(--bp-brand,#EA580C)] bp-ui-control sm:text-base" />
      </label>
      <label className="min-w-0 text-[11px] font-extrabold uppercase tracking-wide text-slate-500">H ({unit}) *
        <input required type="number" inputMode="decimal" min="0.01" step="0.01" value={draft.height} onChange={(event) => update("height", event.target.value)} placeholder="0" className="mt-1 h-11 w-full rounded-lg border border-slate-300 bg-white px-2 text-center text-sm font-bold tabular-nums outline-none focus:border-[var(--bp-brand,#EA580C)] bp-ui-control sm:text-base" />
      </label>
      <label className="min-w-0 text-[11px] font-extrabold uppercase tracking-wide text-slate-500">Qty
        <input type="number" inputMode="numeric" min="1" step="1" value={draft.quantity} onChange={(event) => update("quantity", event.target.value)} className="mt-1 h-11 w-full rounded-lg border border-slate-300 bg-white px-2 text-center text-sm font-bold tabular-nums outline-none focus:border-[var(--bp-brand,#EA580C)] bp-ui-control sm:text-base" />
      </label>
    </div>

    <label className="block text-[11px] font-extrabold uppercase tracking-wide text-slate-500">Label (optional)
      <input value={draft.name} onChange={(event) => update("name", event.target.value)} placeholder={`e.g. Main ${draft.type}`} className="mt-1 h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-semibold outline-none focus:border-[var(--bp-brand,#EA580C)] bp-ui-control" />
    </label>

    <div className={`flex items-center justify-between gap-3 rounded-xl p-3 ${draft.deduct ? "bg-orange-50" : "bg-emerald-50"}`}>
      <div>
        <p className={`text-[11px] font-extrabold uppercase ${draft.deduct ? "text-orange-700" : "text-emerald-700"}`}>{draft.deduct ? "Deduction area" : "Addition area"}</p>
        <b className={`text-lg tabular-nums ${draft.deduct ? "text-orange-700" : "text-emerald-700"}`}>{draft.deduct ? "− " : "+ "}{areaText(liveArea)}</b>
      </div>
      <button disabled={saving} className="min-h-11 rounded-xl bg-[var(--bp-brand,#EA580C)] px-5 font-bold text-white disabled:opacity-50 bp-ui-action">{saving ? "Saving..." : draft.deduct ? "Save Deduction" : "Save Addition"}</button>
    </div>
  </form></DialogShell>;
}
