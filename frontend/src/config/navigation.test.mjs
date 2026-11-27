import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { GROUPS, activeNavigation, visibleNavigation } from './navigation.js';
import { consolidateSidebarNavigation } from '../utils/hiringNavigation.js';

test('customer work navigation excludes contractor-only rescheduling', () => {
  const customer = visibleNavigation('CUSTOMER').map(entry => entry.route);
  assert.ok(customer.includes('/work-schedules'));
  assert.ok(customer.includes('/work-changes'));
  assert.ok(!customer.includes('/work-reschedules'));
  assert.ok(visibleNavigation('CONTRACTOR').some(entry => entry.route === '/work-schedules' && entry.aliases?.includes('/work-reschedules')));
});

test('painter work destinations respect resolved and unavailable employment', () => {
  const marketplace = ['/jobs', '/applicator-bookings', '/applicator-availability'];
  const freelance = visibleNavigation('PAINTER', 'freelance').map(entry => entry.route);
  for (const route of marketplace) assert.ok(freelance.includes(route));
  for (const employment of ['in-house', 'loading', 'unavailable']) {
    const routes = visibleNavigation('PAINTER', employment).map(entry => entry.route);
    for (const route of marketplace) assert.ok(!routes.includes(route));
    assert.ok(routes.includes('/painter-assignments'));
    assert.ok(routes.includes('/messages'));
  }
  assert.ok(visibleNavigation('PAINTER', 'in-house').some(entry => entry.route === '/in-house-applicators'));
});

test('every visible navigation item belongs to a rendered sidebar group for each role', () => {
  for (const role of ['CONTRACTOR', 'PAINTER', 'CUSTOMER', 'ADMIN', 'SUPPORT']) {
    for (const entry of visibleNavigation(role, 'in-house')) {
      if (entry.group === 'Account') continue; // These links render in the fixed footer.
      assert.ok(GROUPS.includes(entry.group), `${role} ${entry.id} uses missing sidebar group ${entry.group}`);
    }
  }
});

test('every visible deep link and alias has a declared React route', () => {
  const app = readFileSync(fileURLToPath(new URL('../App.jsx', import.meta.url)), 'utf8');
  const routes = new Set([...app.matchAll(/<Route\s+path="([^"]+)"/g)].map(match => match[1]));
  for (const role of ['CONTRACTOR', 'PAINTER', 'CUSTOMER', 'ADMIN', 'SUPPORT']) {
    const targets = new Set(visibleNavigation(role).flatMap(entry => [entry.route, ...(entry.aliases || [])]));
    for (const target of targets) {
      const path = target.split('?')[0];
      assert.ok(routes.has(path), `${role} navigation target ${path} has no route declaration`);
    }
  }
});

test('contractor navigation consolidates into plain-language groups including Labour Feed', () => {
  const byId = Object.fromEntries(visibleNavigation('CONTRACTOR').map(entry => [entry.id, entry]));
  assert.equal(byId.customers.group, 'Clients & Sites');
  assert.equal(byId.tasks.group, 'Clients & Sites');
  assert.equal(byId.properties.group, 'Clients & Sites');
  assert.equal(byId.quotations.group, 'Quotes & Money');
  assert.equal(byId.schedules.group, 'Projects & Team');
  assert.equal(byId.completed.group, 'Projects & Team');
  assert.equal(byId.projects.group, 'Projects & Team');
  assert.equal(byId.employees.group, 'Projects & Team');
  assert.equal(byId['painter-contacts'].group, 'Jobs & Network');
  assert.equal(byId['labour-feed'].group, 'Jobs & Network');
  assert.ok(visibleNavigation('PAINTER').some(entry => entry.id === 'labour-feed'));
});

test('contractor hiring and B2B destinations stay separately discoverable', () => {
  const entries = visibleNavigation('CONTRACTOR');
  for (const id of ['jobs', 'job-activity', 'bookings', 'painter-contacts', 'referrals', 'network', 'labour-feed']) {
    assert.equal(entries.find(entry => entry.id === id)?.group, 'Jobs & Network', `${id} should be in Jobs & Network`);
  }
  assert.equal(entries.find(entry => entry.id === 'subcontracts')?.group, 'Projects & Team');
  assert.equal(entries.find(entry => entry.id === 'invoices')?.group, 'Quotes & Money');
  assert.equal(entries.find(entry => entry.id === 'receipts')?.group, 'Quotes & Money');
});

test('painter navigation separates finding work from active work and keeps earnings', () => {
  const entries = visibleNavigation('PAINTER', 'freelance');
  for (const id of ['available-work', 'painter-applications', 'painter-bookings', 'availability']) {
    assert.equal(entries.find(entry => entry.id === id)?.group, 'Find Work', `${id} should be grouped under Find Work`);
  }
  assert.equal(entries.find(entry => entry.id === 'assignments')?.group, 'My Work');
  assert.equal(entries.find(entry => entry.id === 'painter-history')?.route, '/job-activity?section=HISTORY');
  assert.equal(entries.find(entry => entry.id === 'painter-history')?.group, 'My Work');
  assert.equal(entries.find(entry => entry.id === 'earnings')?.group, 'My Work');
});

test('customer direct measurement access and admin workflows remain visible', () => {
  const customer = visibleNavigation('CUSTOMER');
  assert.ok(customer.some(entry => entry.route === '/measurement-access'));
  assert.ok(customer.some(entry => entry.route === '/work-schedules'));
  const adminRoutes = new Set(visibleNavigation('ADMIN').map(entry => entry.route));
  for (const route of ['/contractors', '/painters', '/billing', '/revenue', '/customer-connections', '/admin-integrations']) {
    assert.ok(adminRoutes.has(route), `Admin route ${route} remains visible`);
  }
});

test('painter appearance remains available through Settings without a duplicate sidebar item', () => {
  const painter = visibleNavigation('PAINTER');
  assert.ok(painter.some(entry => entry.id === 'settings' && entry.aliases.includes('/appearance')));
  assert.ok(!painter.some(entry => entry.id === 'appearance'));
});

test('contractor CRM exposes one Leads menu item while preserving legacy lead routes', () => {
  const contractor = visibleNavigation('CONTRACTOR');
  const leads = contractor.filter(entry => entry.label === 'Leads');
  assert.equal(leads.length, 1);
  assert.equal(leads[0].route, '/opportunities');
  assert.ok(!contractor.some(entry => entry.id === 'leads'));
  const app = readFileSync(fileURLToPath(new URL('../App.jsx', import.meta.url)), 'utf8');
  assert.match(app, /path="\/leads"/);
});

test('account links stay merged cleanly in the main sidebar menu without a duplicate Account group', () => {
  assert.ok(!GROUPS.includes('Account'));
  for (const role of ['CONTRACTOR', 'PAINTER', 'CUSTOMER', 'ADMIN', 'SUPPORT']) {
    assert.ok(visibleNavigation(role).some(entry => entry.group === 'Account'));
  }
  const sidebar = readFileSync(fileURLToPath(new URL('../components/Sidebar.jsx', import.meta.url)), 'utf8');
  assert.match(sidebar, /account\.map\(\(entry\)\s*=>\s*renderLink\(entry,\s*rail\)\)/);
  assert.ok(!sidebar.includes('ws-nav-account-row'));
});

test('sidebar hubs keep daily menus compact while highlighting sub-routes on their parent hub', () => {
  const contractor = consolidateSidebarNavigation(visibleNavigation('CONTRACTOR'), 'CONTRACTOR').filter(e => e.group !== 'Account');
  assert.ok(contractor.length <= 9, `Expected <= 9 contractor sidebar items, got ${contractor.length}`);
  assert.equal(activeNavigation(contractor, '/site-visits')?.label, 'Customers & Visits');
  assert.equal(activeNavigation(contractor, '/contractor-revenue')?.label, 'Payments');
  assert.equal(activeNavigation(contractor, '/labour-feed')?.label, 'Team & Jobs');
  assert.equal(activeNavigation(contractor, '/master-services')?.label, 'Settings');

  const customer = consolidateSidebarNavigation(visibleNavigation('CUSTOMER'), 'CUSTOMER').filter(e => e.group !== 'Account');
  assert.ok(customer.length <= 6, `Expected <= 6 customer sidebar items, got ${customer.length}`);
  assert.equal(activeNavigation(customer, '/measurement-access')?.label, 'My Properties');

  const painterFreelance = consolidateSidebarNavigation(visibleNavigation('PAINTER', 'freelance'), 'PAINTER').filter(e => e.group !== 'Account');
  assert.ok(painterFreelance.length <= 6);
  assert.ok(painterFreelance.some(e => e.route === '/labour-feed'));

  const painterInHouse = consolidateSidebarNavigation(visibleNavigation('PAINTER', 'in-house'), 'PAINTER').filter(e => e.group !== 'Account');
  assert.ok(painterInHouse.length <= 5);
  assert.ok(!painterInHouse.some(e => e.route === '/jobs'));
});
