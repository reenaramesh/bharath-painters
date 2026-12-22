import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Copy, ExternalLink, Share2 } from "lucide-react";
import { profileImageStyle } from "../utils/profileImagePosition";

export default function PainterDigitalCard({ data }) {
  const [message, setMessage] = useState("");
  useEffect(() => {
    const photo = [...document.images].find((image) => image.src === data.photo);
    if (photo) Object.assign(photo.style, profileImageStyle(data.photo_position));
  }, [data.photo, data.photo_position]);
  const detail = Object.fromEntries((data.details || []).map((item) => [item.label, item.value]));
  const skills = String(detail.Skills || "").split(",").map((part) => part.trim()).filter(Boolean);
  const places = String(detail["Preferred locations"] || "").split(",").map((part) => part.trim()).filter(Boolean);

  async function share() {
    try {
      if (navigator.share) await navigator.share({ title: `${data.title} | ${data.platform_name || "Bharath Apps"}`, url: data.profile_url });
      else { await navigator.clipboard.writeText(data.profile_url); setMessage("Profile link copied."); }
    } catch (error) {
      if (error.name !== "AbortError") setMessage("Profile could not be shared.");
    }
  }

  async function copyId() {
    try {
      await navigator.clipboard.writeText(data.bharath_id || "");
      setMessage("Profile ID copied.");
    } catch {
      setMessage("Profile ID could not be copied.");
    }
  }

  return <div className="mx-auto max-w-4xl space-y-4 pb-8"><header className="bp-ui-page-header"><p className="text-xs font-bold uppercase tracking-widest text-[var(--bp-color-brand,#5740ec)]">Digital identity</p><h1 className="mt-1 text-2xl font-extrabold sm:text-3xl bp-ui-page-title">My professional profile</h1></header><article className="overflow-hidden rounded-2xl border border-[var(--bp-color-border,#e1e6f2)] bg-white shadow-sm"><div className="h-28 bg-gradient-to-r from-[#0d1736] via-[#27246e] to-[#5740ec] px-5 py-5 text-sm font-extrabold text-white sm:h-32 sm:px-7">{data.platform_name || "Bharath Apps"}</div><div className="relative mx-4 -mt-8 flex items-start gap-3 sm:mx-7 sm:-mt-12 sm:gap-5"><span className="grid h-[105px] w-[88px] shrink-0 place-items-center overflow-hidden rounded-2xl border-[3px] border-white bg-[#eef2ff] text-center text-[10px] text-slate-500 shadow-lg sm:h-[145px] sm:w-[132px] sm:border-[5px]">{data.photo ? <img src={data.photo} alt={data.title} className="h-full w-full object-cover" /> : "Photo not added"}</span><div className="min-w-0 pt-8 sm:pt-14"><p className="text-[10px] font-extrabold uppercase tracking-widest text-[var(--bp-color-brand,#5740ec)]">{data.subtitle || "Employee"}</p><h2 className="mt-1 text-xl font-extrabold text-[#0d1736] sm:text-3xl bp-ui-section-heading">{data.title}</h2><div className="mt-1.5 flex flex-wrap items-center gap-2"><button type="button" onClick={copyId} className="inline-flex items-center gap-1.5 rounded-full border border-indigo-200 bg-indigo-50 px-2.5 py-0.5 text-xs font-bold text-[#5740ec] hover:bg-indigo-100"><Copy className="h-3 w-3" /><span>Profile ID: {data.bharath_id}</span></button>{data.verified && <span className="inline-block rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-bold text-emerald-700">Verified professional</span>}</div></div></div><div className="flex flex-wrap gap-2 px-4 pb-5 pt-4 sm:px-7"><button type="button" onClick={share} className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-[var(--bp-color-brand,#5740ec)] px-4 text-xs font-bold text-white sm:text-sm bp-ui-action"><Share2 className="h-4 w-4" />Share profile</button><a href={data.profile_url} target="_blank" rel="noreferrer" className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-[var(--bp-color-border,#e1e6f2)] px-4 text-xs font-bold text-[#0d1736] sm:text-sm"><ExternalLink className="h-4 w-4" />Open public profile</a><Link to="/settings?tab=personal" className="inline-flex min-h-11 items-center rounded-xl border border-[var(--bp-color-border,#e1e6f2)] px-4 text-xs font-bold text-[#0d1736] sm:text-sm">Edit profile</Link></div>{message && <p role="status" className="mx-4 mb-4 text-xs font-semibold text-[#5740ec] sm:mx-7">{message}</p>}<div className="grid gap-3 border-t border-[var(--bp-color-border,#e1e6f2)] bg-[#f5f7fc] p-4 sm:grid-cols-[1fr_150px] sm:p-7"><section className="rounded-2xl border border-[var(--bp-color-border,#e1e6f2)] bg-white p-4 sm:p-5"><h3 className="font-extrabold">Professional profile</h3><div className="mt-4 grid grid-cols-2 gap-2"><Stat value={detail["Years of experience"] || "-"} label="Years of experience" /><Stat value={skills.length} label="Skills" /></div><h4 className="mt-5 text-xs font-bold">Skills</h4><Chips values={skills} /><h4 className="mt-5 text-xs font-bold">Current location</h4><p className="mt-2 text-xs text-slate-500">{detail["Current location"] || "Not added"}</p><h4 className="mt-5 text-xs font-bold">Preferred locations</h4><Chips values={places} /></section><aside className="hidden rounded-2xl border border-[var(--bp-color-border,#e1e6f2)] bg-white p-4 sm:block"><img src={data.qr_image} alt="Profile verification QR" className="w-full" /><p className="mt-2 text-center text-[10px] text-slate-500">Scan to verify profile</p></aside></div><div className="px-4 py-3 text-[10px] text-slate-500 sm:px-7">Verified by Bharath Painters</div></article></div>;
}

function Stat({ value, label }) { return <div className="rounded-xl bg-[#eaf4f8] p-3"><strong className="block text-lg font-extrabold text-[#1c5f7c]">{value}</strong><small className="text-[10px] text-[#607786]">{label}</small></div>; }
function Chips({ values }) { return values.length ? <div className="mt-2 flex flex-wrap gap-1.5">{values.map((value) => <span key={value} className="rounded-lg bg-[#eaf4f8] px-2 py-1.5 text-[11px] font-bold text-[#235c76]">{value}</span>)}</div> : <p className="mt-2 text-xs text-slate-500">Not added.</p>; }
