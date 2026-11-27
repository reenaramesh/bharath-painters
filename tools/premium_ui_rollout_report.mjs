import fs from 'node:fs';
import { routePresentation } from '../frontend/src/config/routePresentation.js';

const root = 'docs/ui-transformation/';
const audit = JSON.parse(fs.readFileSync(`${root}route-audit.json`, 'utf8'));
const qa = JSON.parse(fs.readFileSync('qa/premium-ui/results.json', 'utf8'));
const rows = audit.routes.map(row => {
  const check = qa.coverage.find(item => item.route === row.route);
  return {
    route: row.route, page: row.page_file, batch: row.batch,
    module: routePresentation(row.route.replace(/:[^/]+/g, '711')).module,
    surface: row.surface, presentation: check?.status === 'excluded' ? 'development-only' : 'shared system applied',
    browser: check?.status || 'not tested',
    tested_role: check?.role || null,
    fixture_limits: check?.unknown_fixture_endpoints || [],
    authorization: row.authorization_note,
  };
});
fs.writeFileSync(`${root}transformation-checklist.json`, JSON.stringify({
  date: '2026-10-29', scope: 'Presentation coverage is not workflow verification. Browser records are synthetic fixtures.', rows,
}, null, 2) + '\n');
const escape = value => String(value || '').replaceAll('|', '\\|');
fs.writeFileSync(`${root}transformation-checklist.md`, [
  '# Premium transformation route checklist', '',
  'Original inventory preserved in route-audit.json. Shared presentation applies to production public/authenticated surfaces. A rendered fixture is not an end-to-end workflow test. Redirects and missing API fixtures are listed explicitly; four development routes are excluded.', '',
  '| Route | Page | Presentation | Browser status | Fixture limits |',
  '| --- | --- | --- | --- | --- |',
  ...rows.map(row => `| ${escape(row.route)} | ${escape(row.page)} | ${row.presentation} | ${row.browser} | ${escape(row.fixture_limits.join(', '))} |`), '',
].join('\n'));
console.log(`Wrote ${rows.length} route checklist entries.`);
