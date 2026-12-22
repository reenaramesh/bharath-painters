import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import ContractorProfileAdapter, { ContractorProfileSkeleton } from "../components/ContractorProfileAdapter";
import { loadContractorPublicProfile } from "../utils/contractorPublicProfile.js";

export default function PublicContractorProfile() {
  const { bharathId } = useParams();
  const navigate = useNavigate();
  const trimmedId = String(bharathId || "").trim();
  const [lookupId, setLookupId] = useState(trimmedId);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    setLookupId(trimmedId);
    if (!trimmedId) {
      setData(null);
      setError("");
      return undefined;
    }
    let active = true;
    setData(null);
    setError("");
    loadContractorPublicProfile(trimmedId)
      .then((value) => {
        if (active) setData(value);
      })
      .catch((err) => {
        if (active) setError(err?.message || "This verified contractor profile is unavailable. Please try again.");
      });
    return () => {
      active = false;
    };
  }, [trimmedId, attempt]);

  function handleLookup(event) {
    event.preventDefault();
    const next = lookupId.trim();
    if (!next) return;
    navigate(`/contractor-profile/${encodeURIComponent(next)}`);
  }

  if (!trimmedId || error) {
    return (
      <main className="bp-public-profile mx-auto max-w-xl min-w-0 p-4 sm:p-6">
        <section className="rounded-2xl border border-[var(--bp-color-border,#e1e6f2)] bg-white p-6 shadow-sm space-y-4">
          <span className="inline-flex rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-[#5740ec]">
            Profile ID Required
          </span>
          <h1 className="text-xl font-extrabold text-[#0d1736]">
            {error ? "Verified Public Profile Unavailable" : "Enter a Contractor Profile ID"}
          </h1>
          <p className="text-sm text-slate-600">
            {error || "A valid Bharath Profile ID (for example, BP-K-000042) is required to view a public contractor profile."}
          </p>
          <form onSubmit={handleLookup} className="flex flex-wrap gap-2">
            <input
              type="text"
              required
              value={lookupId}
              onChange={(e) => setLookupId(e.target.value)}
              placeholder="Enter Profile ID (e.g. BP-K-000042)"
              aria-label="Contractor Profile ID"
              className="min-h-11 flex-1 min-w-[180px] rounded-xl border border-[var(--bp-color-border,#e1e6f2)] px-3.5 text-sm font-semibold text-[#0d1736] outline-none focus:border-[#5740ec]"
            />
            <button
              type="submit"
              className="min-h-11 rounded-xl bg-[var(--bp-color-brand,#5740ec)] px-4 text-sm font-bold text-white hover:opacity-95"
            >
              View Profile
            </button>
          </form>
          {error && (
            <button
              type="button"
              className="min-h-11 rounded-xl border border-[var(--bp-color-border,#e1e6f2)] px-4 text-sm font-semibold text-[#0d1736]"
              onClick={() => setAttempt((current) => current + 1)}
            >
              Retry Lookup
            </button>
          )}
        </section>
      </main>
    );
  }

  return (
    <main className="bp-public-profile mx-auto max-w-5xl min-w-0 p-2 sm:p-4">
      {data ? <ContractorProfileAdapter data={data} /> : <ContractorProfileSkeleton />}
    </main>
  );
}
