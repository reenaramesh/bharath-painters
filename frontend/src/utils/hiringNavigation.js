export const CONTRACTOR_HIRING_IDS = ['jobs', 'job-activity', 'bookings', 'painter-contacts', 'referrals'];

// Group the already-authorized destinations for sidebar presentation only.
// Keep the source navigation unchanged for permissions and workspace sections.
export function consolidateHiringNavigation(entries, role) {
  if (role !== 'CONTRACTOR') return entries;
  const sections = CONTRACTOR_HIRING_IDS.map(id => entries.find(entry => entry.id === id)).filter(Boolean);
  if (!sections.length) return entries;
  const primary = sections[0];
  const combined = {
    ...primary,
    id: 'hiring-workspace',
    label: 'Jobs & Applications',
    aliases: [...new Set(sections.flatMap(entry => [entry.route, ...(entry.aliases || [])]))].filter(route => route !== primary.route),
    searchTerms: sections.map(entry => entry.label).join(' '),
    sections,
    badge: sections.find(entry => entry.id === 'bookings')?.badge,
  };
  let inserted = false;
  return entries.flatMap(entry => {
    if (!CONTRACTOR_HIRING_IDS.includes(entry.id)) return [entry];
    if (inserted) return [];
    inserted = true;
    return [combined];
  });
}

export function consolidateScheduleNavigation(entries, role) {
  if (!["CONTRACTOR", "CUSTOMER"].includes(role)) return entries;
  const sections = entries.filter(entry => ["schedules", "completed"].includes(entry.id));
  if (sections.length < 2) return entries;
  const primary = sections.find(entry => entry.id === "schedules");
  return entries.flatMap(entry => entry.id === "completed" ? [] : entry.id === "schedules" ? [{
    ...primary,
    id: "schedule-workspace",
    label: "Work schedules",
    aliases: [...new Set(sections.flatMap(section => [section.route, ...(section.aliases || [])]))].filter(route => route !== primary.route),
    searchTerms: sections.map(section => section.label).join(" "),
    sections,
  }] : [entry]);
}

const SIDEBAR_HUBS = {
  CONTRACTOR: [
    { id: "dashboard", label: "Dashboard", memberIds: ["dashboard"] },
    { id: "customers", label: "Customers & Visits", memberIds: ["customers", "opportunities", "tasks", "call-inbox", "site-visits", "connected-sites"] },
    { id: "properties", label: "Properties", memberIds: ["properties", "property-management"] },
    { id: "quotations", label: "Quotations", memberIds: ["quotations"] },
    { id: "schedules", label: "Work & Dates", memberIds: ["schedule-workspace", "schedules", "completed", "work-changes", "photos", "reviews", "projects"] },
    { id: "employees", label: "Team & Jobs", memberIds: ["employees", "hiring-workspace", "jobs", "job-activity", "bookings", "painter-contacts", "referrals", "labour-feed", "subcontracts", "network"] },
    { id: "invoices", label: "Payments", memberIds: ["invoices", "receipts"] },
    { id: "messages", label: "Messages", memberIds: ["messages", "requests", "support"] },
    { id: "settings", label: "Settings", memberIds: ["settings", "services", "reports", "subscription", "colors", "activity", "appearance"], dividerBefore: true },
  ],
  CUSTOMER: [
    { id: "customer-dashboard", label: "Home", memberIds: ["customer-dashboard"] },
    { id: "customer-properties", label: "My Properties", memberIds: ["customer-properties", "measurement-access"] },
    { id: "customer-quotations", label: "Quotations", memberIds: ["customer-quotations"] },
    { id: "schedules", label: "Work Progress", memberIds: ["schedule-workspace", "schedules", "completed", "work-changes", "photos"] },
    { id: "customer-invoices", label: "Payments", memberIds: ["customer-invoices"] },
    { id: "messages", label: "Messages & Help", memberIds: ["messages", "requests", "connections", "customer-reviews", "support", "colors", "activity", "appearance"], dividerBefore: true },
  ],
  PAINTER: [
    { id: "dashboard", label: "Home", memberIds: ["dashboard"] },
    { id: "assignments", label: "My Work", memberIds: ["assignments", "my-leads", "painter-history", "employment", "photos", "reviews"] },
    { id: "available-work", label: "Find Jobs", memberIds: ["available-work", "painter-applications", "painter-bookings", "availability"] },
    { id: "labour-feed", label: "Labour Feed", memberIds: ["labour-feed"] },
    { id: "earnings", label: "My Earnings", memberIds: ["earnings"] },
    { id: "messages", label: "Messages & Settings", memberIds: ["messages", "support", "settings", "subscription", "colors", "activity"], dividerBefore: true },
  ],
};

// Collapse authorized role destinations into <= 9 flat daily task hubs for the sidebar
// while keeping every route reachable via aliases and top in-page workspace tabs.
export function consolidateSidebarNavigation(entries, role) {
  const hubs = SIDEBAR_HUBS[role];
  if (!hubs) return entries;
  const accountEntries = entries.filter(entry => entry.group === "Account");
  const result = [];
  for (const hub of hubs) {
    const members = hub.memberIds.map(id => entries.find(entry => entry.id === id)).filter(Boolean);
    if (!members.length) continue;
    const primary = members.find(entry => entry.id === hub.id) || members[0];
    const badges = [...new Set(members.flatMap(member => [...(member.badges || []), ...(member.badge ? [member.badge] : [])]))];
    const aliases = [...new Set(members.flatMap(member => [member.route, ...(member.aliases || [])]))].filter(route => route !== primary.route);
    const searchTerms = [...new Set(members.flatMap(member => [member.label, ...(member.searchTerms ? [member.searchTerms] : [])]))].join(" ");
    result.push({
      ...primary,
      label: hub.label,
      group: "Workspace",
      aliases,
      badges,
      badge: badges[0],
      searchTerms,
      dividerBefore: Boolean(hub.dividerBefore),
      flatHub: true,
    });
  }
  return [...result, ...accountEntries];
}
