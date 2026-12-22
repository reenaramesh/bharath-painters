import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  BadgeCheck,
  BriefcaseBusiness,
  CalendarDays,
  Camera,
  Heart,
  MapPin,
  MessageCircle,
  Send,
  Star,
  Trash2,
  UserCheck,
  UserPlus,
  Users,
} from "lucide-react";
import api from "../api/client";
import useAuth from "../context/useAuth";
import { Button, EmptyState, LoadingState, PageHeader } from "../components/ui";

const POST_TYPES = [
  { id: "WORK_SHOWCASE", label: "Work showcase" },
  { id: "AVAILABILITY", label: "Available for work" },
  { id: "CREW_NEEDED", label: "Crew / day-wage needed" },
  { id: "TIP_UPDATE", label: "Site update / tip" },
];

const POST_TYPE_BADGES = {
  WORK_SHOWCASE: "bg-indigo-50 text-indigo-700",
  AVAILABILITY: "bg-emerald-50 text-emerald-700",
  CREW_NEEDED: "bg-amber-50 text-amber-800",
  TIP_UPDATE: "bg-slate-100 text-slate-700",
};

export default function LabourFeed() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [posts, setPosts] = useState([]);
  const [network, setNetwork] = useState({ connections: [], incoming_requests: [], outgoing_requests: [], suggestions: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [filterType, setFilterType] = useState("");
  const [followingOnly, setFollowingOnly] = useState(false);
  const [cityFilter, setCityFilter] = useState("");
  const [posting, setPosting] = useState(false);
  const [composer, setComposer] = useState({
    post_type: user?.role === "CONTRACTOR" ? "CREW_NEEDED" : "WORK_SHOWCASE",
    title: "",
    body: "",
    city: "",
    trade: "",
    daily_wage: "",
    workers_needed: "",
    available_from: "",
    available_to: "",
    photo: null,
    before_photo: null,
  });
  const [commentDrafts, setCommentDrafts] = useState({});
  const [busyId, setBusyId] = useState(null);

  const load = useCallback(async () => {
    setError("");
    try {
      const params = {};
      if (filterType) params.post_type = filterType;
      if (followingOnly) params.following = "1";
      if (cityFilter.trim()) params.city = cityFilter.trim();
      const [feedRes, connRes] = await Promise.all([
        api.get("/jobs/network-feed/", { params }),
        api.get("/jobs/network-connections/"),
      ]);
      setPosts(Array.isArray(feedRes.data) ? feedRes.data : []);
      setNetwork(connRes.data || { connections: [], incoming_requests: [], outgoing_requests: [], suggestions: [] });
    } catch (err) {
      setError(err.response?.data?.detail || "Labour feed could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [filterType, followingOnly, cityFilter]);

  useEffect(() => {
    load();
  }, [load]);

  async function publishPost(event) {
    event.preventDefault();
    if (!composer.body.trim() || posting) return;
    setPosting(true);
    setError("");
    setNotice("");
    try {
      const formData = new FormData();
      formData.append("post_type", composer.post_type);
      formData.append("title", composer.title.trim());
      formData.append("body", composer.body.trim());
      formData.append("city", composer.city.trim());
      formData.append("trade", composer.trade.trim());
      if (composer.daily_wage) formData.append("daily_wage", composer.daily_wage);
      if (composer.workers_needed) formData.append("workers_needed", composer.workers_needed);
      if (composer.available_from) formData.append("available_from", composer.available_from);
      if (composer.available_to) formData.append("available_to", composer.available_to);
      if (composer.photo) formData.append("photo", composer.photo);
      if (composer.before_photo) formData.append("before_photo", composer.before_photo);
      const { data } = await api.post("/jobs/network-feed/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setPosts((current) => [data, ...current]);
      setComposer((c) => ({
        ...c,
        title: "",
        body: "",
        daily_wage: "",
        workers_needed: "",
        available_from: "",
        available_to: "",
        photo: null,
        before_photo: null,
      }));
      setNotice("Post published to the network feed.");
    } catch (err) {
      setError(Object.values(err.response?.data || {}).flat().join(" ") || "Post could not be published.");
    } finally {
      setPosting(false);
    }
  }

  async function toggleLike(post) {
    try {
      const { data } = await api.post(`/jobs/network-feed/${post.id}/react/`);
      setPosts((current) =>
        current.map((p) => (p.id === post.id ? { ...p, liked_by_me: data.liked_by_me, likes_count: data.likes_count } : p)),
      );
    } catch (err) {
      setError(err.response?.data?.detail || "Could not update reaction.");
    }
  }

  async function addComment(postId, event) {
    event.preventDefault();
    const body = (commentDrafts[postId] || "").trim();
    if (!body) return;
    try {
      const { data } = await api.post(`/jobs/network-feed/${postId}/comments/`, { body });
      setPosts((current) =>
        current.map((p) =>
          p.id === postId
            ? { ...p, comments_count: p.comments_count + 1, comments: [...(p.comments || []), data].slice(-5) }
            : p,
        ),
      );
      setCommentDrafts((c) => ({ ...c, [postId]: "" }));
    } catch (err) {
      setError(err.response?.data?.detail || "Comment could not be posted.");
    }
  }

  async function deletePost(postId) {
    try {
      await api.delete(`/jobs/network-feed/${postId}/`);
      setPosts((current) => current.filter((p) => p.id !== postId));
    } catch (err) {
      setError(err.response?.data?.detail || "Post could not be removed.");
    }
  }

  async function sendConnect(recipientId) {
    setBusyId(`connect-${recipientId}`);
    try {
      await api.post("/jobs/network-connections/", { recipient_id: recipientId });
      setNotice("Connection request sent.");
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Connection request failed.");
    } finally {
      setBusyId(null);
    }
  }

  async function respondConnection(connectionId, action) {
    setBusyId(`conn-${connectionId}`);
    try {
      await api.post(`/jobs/network-connections/${connectionId}/respond/`, { action });
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Connection could not be updated.");
    } finally {
      setBusyId(null);
    }
  }

  async function quickBook(post) {
    setBusyId(`book-${post.id}`);
    setError("");
    try {
      await api.post(`/jobs/network-feed/${post.id}/quick-book/`);
      setNotice(`Booking request sent to ${post.author.name}.`);
    } catch (err) {
      setError(err.response?.data?.detail || "Booking request could not be sent.");
    } finally {
      setBusyId(null);
    }
  }

  function openChat(author) {
    if (author.role === "PAINTER" && user?.role === "CONTRACTOR") {
      navigate(`/messages?painter_id=${author.id}`);
      return;
    }
    navigate("/messages");
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        eyebrow="Labour & Contractor Hub"
        title="Work & Labour Feed"
        description="Share work showcases, post today's availability or crew requirements, connect with verified peers, and book directly."
        actions={
          <div className="flex flex-wrap gap-2">
            <Link to="/painter-seeking" className="inline-flex min-h-11 items-center rounded-xl border bg-white px-4 text-sm font-semibold">
              Availability board
            </Link>
            <Link to="/jobs" className="inline-flex min-h-11 items-center rounded-xl bg-slate-950 px-4 text-sm font-semibold text-white">
              Job postings
            </Link>
          </div>
        }
      />

      {error && <div role="alert" className="rounded-xl bg-red-50 p-4 text-sm text-red-700">{error}</div>}
      {notice && <div role="status" className="rounded-xl bg-emerald-50 p-4 text-sm text-emerald-800">{notice}</div>}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0 space-y-5">
          {/* Composer */}
          <form onSubmit={publishPost} className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
            <div className="flex flex-wrap gap-2">
              {POST_TYPES.map((type) => (
                <button
                  key={type.id}
                  type="button"
                  onClick={() => setComposer((c) => ({ ...c, post_type: type.id }))}
                  className={`min-h-11 rounded-full px-3.5 text-xs font-bold ${composer.post_type === type.id ? "bg-slate-950 text-white" : "border border-slate-200 bg-slate-50 text-slate-700"}`}
                >
                  {type.label}
                </button>
              ))}
            </div>
            <input
              value={composer.title}
              onChange={(e) => setComposer((c) => ({ ...c, title: e.target.value }))}
              placeholder="Headline (e.g., 3BHK Texture Finish in Indiranagar / 4 Painters Available Today)"
              className="min-h-11 w-full rounded-xl border border-slate-300 px-3.5 text-sm bp-ui-control"
            />
            <textarea
              required
              rows={3}
              value={composer.body}
              onChange={(e) => setComposer((c) => ({ ...c, body: e.target.value }))}
              placeholder="Share work details, paint system used, availability dates, or crew requirements..."
              className="w-full rounded-xl border border-slate-300 p-3.5 text-sm bp-ui-control"
            />
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <input
                value={composer.city}
                onChange={(e) => setComposer((c) => ({ ...c, city: e.target.value }))}
                placeholder="City / Area"
                className="min-h-11 rounded-xl border border-slate-300 px-3 text-sm bp-ui-control"
              />
              <input
                value={composer.trade}
                onChange={(e) => setComposer((c) => ({ ...c, trade: e.target.value }))}
                placeholder="Trade (e.g., Interior, Texture)"
                className="min-h-11 rounded-xl border border-slate-300 px-3 text-sm bp-ui-control"
              />
              <input
                type="number"
                inputMode="decimal"
                value={composer.daily_wage}
                onChange={(e) => setComposer((c) => ({ ...c, daily_wage: e.target.value }))}
                placeholder="Daily wage (₹)"
                className="min-h-11 rounded-xl border border-slate-300 px-3 text-sm bp-ui-control"
              />
              {composer.post_type === "CREW_NEEDED" ? (
                <input
                  type="number"
                  inputMode="numeric"
                  value={composer.workers_needed}
                  onChange={(e) => setComposer((c) => ({ ...c, workers_needed: e.target.value }))}
                  placeholder="Workers needed"
                  className="min-h-11 rounded-xl border border-slate-300 px-3 text-sm bp-ui-control"
                />
              ) : (
                <input
                  type="date"
                  aria-label="Available from"
                  value={composer.available_from}
                  onChange={(e) => setComposer((c) => ({ ...c, available_from: e.target.value }))}
                  className="min-h-11 rounded-xl border border-slate-300 px-3 text-sm bp-ui-control"
                />
              )}
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3 border-t pt-3">
              <div className="flex flex-wrap gap-2">
                <label className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-xl border border-slate-300 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50">
                  <Camera size={16} />
                  {composer.photo ? composer.photo.name.slice(0, 18) : "Work photo"}
                  <input
                    type="file"
                    accept="image/*"
                    className="hidden"
                    onChange={(e) => setComposer((c) => ({ ...c, photo: e.target.files?.[0] || null }))}
                  />
                </label>
                <label className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-xl border border-slate-300 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50">
                  <Camera size={16} />
                  {composer.before_photo ? composer.before_photo.name.slice(0, 18) : "Before photo"}
                  <input
                    type="file"
                    accept="image/*"
                    className="hidden"
                    onChange={(e) => setComposer((c) => ({ ...c, before_photo: e.target.files?.[0] || null }))}
                  />
                </label>
              </div>
              <Button type="submit" disabled={posting}>
                <Send size={16} />
                {posting ? "Publishing..." : "Post to feed"}
              </Button>
            </div>
          </form>

          {/* Feed filters */}
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => { setFilterType(""); setFollowingOnly(false); }}
              className={`min-h-11 rounded-full px-3.5 text-xs font-bold ${!filterType && !followingOnly ? "bg-slate-950 text-white" : "border bg-white text-slate-700"}`}
            >
              All posts
            </button>
            <button
              type="button"
              onClick={() => setFollowingOnly((v) => !v)}
              className={`min-h-11 rounded-full px-3.5 text-xs font-bold ${followingOnly ? "bg-slate-950 text-white" : "border bg-white text-slate-700"}`}
            >
              Connections
            </button>
            {POST_TYPES.map((type) => (
              <button
                key={type.id}
                type="button"
                onClick={() => setFilterType((v) => (v === type.id ? "" : type.id))}
                className={`min-h-11 rounded-full px-3.5 text-xs font-bold ${filterType === type.id ? "bg-slate-950 text-white" : "border bg-white text-slate-700"}`}
              >
                {type.label}
              </button>
            ))}
            <input
              value={cityFilter}
              onChange={(e) => setCityFilter(e.target.value)}
              placeholder="Filter by city..."
              className="min-h-11 flex-1 rounded-full border border-slate-300 bg-white px-4 text-xs bp-ui-control sm:max-w-[200px]"
            />
          </div>

          {/* Feed cards */}
          {loading ? (
            <LoadingState label="Loading work & labour feed..." />
          ) : posts.length === 0 ? (
            <EmptyState title="No updates in your area yet" description="Share a work photo, availability update, or crew request above so nearby teams can connect with you." />
          ) : (
            <div className="space-y-4">
              {posts.map((post) => (
                <article key={post.id} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <strong className="text-sm text-slate-950">{post.author.name}</strong>
                        {post.author.is_verified && <BadgeCheck size={16} className="text-blue-600" aria-label="Verified" />}
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                          {post.author.role === "CONTRACTOR" ? "Contractor" : "Painter"}
                        </span>
                        {post.author.rating_avg && (
                          <span className="inline-flex items-center gap-1 text-xs font-semibold text-amber-700">
                            <Star size={13} className="fill-amber-400 text-amber-500" /> {post.author.rating_avg}
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {[post.city || post.author.city, post.trade, new Date(post.created_at).toLocaleDateString("en-IN")].filter(Boolean).join(" · ")}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${POST_TYPE_BADGES[post.post_type] || "bg-slate-100"}`}>
                        {POST_TYPES.find((t) => t.id === post.post_type)?.label || post.post_type}
                      </span>
                      {post.connection?.status === "NONE" && (
                        <button
                          type="button"
                          disabled={busyId === `connect-${post.author.id}`}
                          onClick={() => sendConnect(post.author.id)}
                          className="inline-flex min-h-10 items-center gap-1 rounded-xl border border-slate-300 px-3 text-xs font-bold text-slate-800 hover:bg-slate-50"
                        >
                          <UserPlus size={14} /> Connect
                        </button>
                      )}
                      {post.connection?.status === "ACCEPTED" && (
                        <span className="inline-flex items-center gap-1 rounded-xl bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">
                          <UserCheck size={14} /> Connected
                        </span>
                      )}
                      {post.connection?.status === "PENDING_SENT" && (
                        <span className="rounded-xl bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-600">Requested</span>
                      )}
                      {post.can_delete && (
                        <button
                          type="button"
                          onClick={() => deletePost(post.id)}
                          aria-label="Delete post"
                          className="inline-flex min-h-10 min-w-10 items-center justify-center rounded-xl text-slate-400 hover:bg-red-50 hover:text-red-600"
                        >
                          <Trash2 size={16} />
                        </button>
                      )}
                    </div>
                  </div>

                  {post.title && <h3 className="text-base font-bold text-slate-900">{post.title}</h3>}
                  <p className="whitespace-pre-line text-sm text-slate-700">{post.body}</p>

                  {(post.daily_wage || post.workers_needed || post.available_from) && (
                    <div className="flex flex-wrap gap-2 text-xs font-semibold">
                      {post.daily_wage && <span className="rounded-lg bg-emerald-50 px-2.5 py-1 text-emerald-800">₹{Number(post.daily_wage).toLocaleString("en-IN")} / day</span>}
                      {post.workers_needed && <span className="rounded-lg bg-amber-50 px-2.5 py-1 text-amber-800">{post.workers_needed} workers needed</span>}
                      {post.available_from && (
                        <span className="inline-flex items-center gap-1 rounded-lg bg-blue-50 px-2.5 py-1 text-blue-800">
                          <CalendarDays size={13} /> From {post.available_from}{post.available_to ? ` to ${post.available_to}` : ""}
                        </span>
                      )}
                    </div>
                  )}

                  {(post.before_photo_url || post.photo_url) && (
                    <div className={`grid gap-3 ${post.before_photo_url && post.photo_url ? "sm:grid-cols-2" : ""}`}>
                      {post.before_photo_url && (
                        <figure className="overflow-hidden rounded-xl border bg-slate-50">
                          <img src={post.before_photo_url} alt="Before work" className="h-56 w-full object-cover" />
                          <figcaption className="px-3 py-1.5 text-xs font-semibold text-slate-600">Before</figcaption>
                        </figure>
                      )}
                      {post.photo_url && (
                        <figure className="overflow-hidden rounded-xl border bg-slate-50">
                          <img src={post.photo_url} alt="Work showcase" className="h-56 w-full object-cover" />
                          {post.before_photo_url && <figcaption className="px-3 py-1.5 text-xs font-semibold text-emerald-700">After</figcaption>}
                        </figure>
                      )}
                    </div>
                  )}

                  <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-3">
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => toggleLike(post)}
                        className={`inline-flex min-h-11 items-center gap-1.5 rounded-xl px-3 text-xs font-bold ${post.liked_by_me ? "bg-rose-50 text-rose-700" : "border border-slate-200 text-slate-700"}`}
                      >
                        <Heart size={15} className={post.liked_by_me ? "fill-rose-600 text-rose-600" : ""} />
                        {post.likes_count} {post.likes_count === 1 ? "Like" : "Likes"}
                      </button>
                      <span className="inline-flex min-h-11 items-center gap-1.5 rounded-xl border border-slate-200 px-3 text-xs font-semibold text-slate-600">
                        <MessageCircle size={15} /> {post.comments_count} Comments
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {post.author.id !== user?.id && (
                        <button
                          type="button"
                          onClick={() => openChat(post.author)}
                          className="inline-flex min-h-11 items-center gap-1.5 rounded-xl border border-slate-300 px-3.5 text-xs font-bold text-slate-800 hover:bg-slate-50"
                        >
                          <MessageCircle size={15} /> Message
                        </button>
                      )}
                      {user?.role === "CONTRACTOR" && post.author.role === "PAINTER" && (
                        <button
                          type="button"
                          disabled={busyId === `book-${post.id}`}
                          onClick={() => quickBook(post)}
                          className="inline-flex min-h-11 items-center gap-1.5 rounded-xl bg-slate-950 px-3.5 text-xs font-bold text-white disabled:opacity-50"
                        >
                          <BriefcaseBusiness size={15} /> {busyId === `book-${post.id}` ? "Booking..." : "1-Click Book"}
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Comments */}
                  {post.comments?.length > 0 && (
                    <div className="space-y-2 rounded-xl bg-slate-50 p-3">
                      {post.comments.map((c) => (
                        <div key={c.id} className="text-xs">
                          <strong className="text-slate-900">{c.author.name}:</strong>{" "}
                          <span className="text-slate-700">{c.body}</span>
                        </div>
                      ))}
                    </div>
                  )}
                  <form onSubmit={(e) => addComment(post.id, e)} className="flex gap-2">
                    <input
                      value={commentDrafts[post.id] || ""}
                      onChange={(e) => setCommentDrafts((c) => ({ ...c, [post.id]: e.target.value }))}
                      placeholder="Write a comment..."
                      className="min-h-11 flex-1 rounded-xl border border-slate-300 px-3 text-xs bp-ui-control"
                    />
                    <button type="submit" className="min-h-11 rounded-xl border border-slate-300 px-4 text-xs font-bold text-slate-800 hover:bg-slate-50">
                      Reply
                    </button>
                  </form>
                </article>
              ))}
            </div>
          )}
        </div>

        {/* Right rail */}
        <aside className="space-y-5">
          <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-950">
              <Users size={16} /> Connection requests ({network.incoming_requests?.length || 0})
            </h2>
            <div className="mt-3 space-y-2">
              {network.incoming_requests?.length ? (
                network.incoming_requests.map((req) => (
                  <div key={req.id} className="flex items-center justify-between gap-2 rounded-xl border p-2.5">
                    <div className="min-w-0">
                      <p className="truncate text-xs font-bold text-slate-900">{req.user.name}</p>
                      <p className="text-[11px] text-slate-500">{req.user.role === "CONTRACTOR" ? "Contractor" : "Painter"}{req.user.city ? ` · ${req.user.city}` : ""}</p>
                    </div>
                    <div className="flex gap-1">
                      <button
                        type="button"
                        disabled={busyId === `conn-${req.id}`}
                        onClick={() => respondConnection(req.id, "ACCEPT")}
                        className="min-h-10 rounded-lg bg-emerald-700 px-2.5 text-xs font-bold text-white"
                      >
                        Accept
                      </button>
                      <button
                        type="button"
                        disabled={busyId === `conn-${req.id}`}
                        onClick={() => respondConnection(req.id, "DECLINE")}
                        className="min-h-10 rounded-lg border px-2.5 text-xs font-semibold text-slate-600"
                      >
                        Decline
                      </button>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-xs text-slate-500">No pending connection requests.</p>
              )}
            </div>
          </section>

          <section className="mb-20 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-950">
              <MapPin size={16} /> Suggested crews &amp; contractors
            </h2>
            <div className="mt-3 max-h-[300px] space-y-2 overflow-y-auto pr-1">
              {network.suggestions?.length ? (
                network.suggestions.map((person) => (
                  <div key={person.id} className="flex items-center justify-between gap-2 rounded-xl border p-2.5">
                    <div className="min-w-0">
                      <p className="truncate text-xs font-bold text-slate-900">{person.name}</p>
                      <p className="text-[11px] text-slate-500">
                        {person.role === "CONTRACTOR" ? "Contractor" : "Painter"}{person.city ? ` · ${person.city}` : ""}
                      </p>
                    </div>
                    <button
                      type="button"
                      disabled={busyId === `connect-${person.id}`}
                      onClick={() => sendConnect(person.id)}
                      className="min-h-10 shrink-0 rounded-lg border border-slate-300 px-3 text-xs font-bold text-slate-800 hover:bg-slate-50"
                    >
                      Connect
                    </button>
                  </div>
                ))
              ) : (
                <p className="text-xs text-slate-500">You are connected with everyone nearby.</p>
              )}
            </div>
          </section>
        </aside>
      </div>
    </div>
  );
}
