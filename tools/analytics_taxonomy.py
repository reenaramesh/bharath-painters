"""Generate explicit screen allowlists from existing React routes/navigation.

Run from any directory. Review the generated JSON whenever routes change.
"""
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
app = (root / 'frontend/src/App.jsx').read_text(encoding='utf-8-sig')
navigation = (root / 'frontend/src/config/navigation.js').read_text(encoding='utf-8-sig')
primary, aliases = [], []
for line in navigation.splitlines():
    item = re.search(r'item\("([^"]+)", "[^"]+", "([^"]+)"', line)
    if not item:
        continue
    module, route = item.groups()
    if '?' not in route:
        primary.append((module, route))
    alias = re.search(r'aliases: \[([^]]+)\]', line)
    if alias:
        aliases.extend((module, path) for path in re.findall(r'"([^"]+)"', alias[1]) if '?' not in path)

public = {'/login', '/register', '/customer-register', '/share-contact', '/forgot-password', '/verify-email'}
rows = []
for screen in re.findall(r'<Route\s+path="([^"]+)"', app):
    if screen in public or screen == '*' or screen.startswith(('/preview/', '/contractor-profile/', '/customer-link/', '/employee-activation/', '/join/', '/application-analytics')):
        continue
    matches = [(module, path, True) for module, path in primary if screen == path or screen.startswith(path + '/')]
    matches.extend((module, path, False) for module, path in aliases if screen == path or screen.startswith(path + '/'))
    module = sorted(matches, key=lambda entry: (-len(entry[1]), -entry[2]))[0][0] if matches else screen.split('/')[1]
    rows.append({'screen': screen, 'module': module})
for target in ['backend/application_analytics/taxonomy.json', 'frontend/src/analytics/taxonomy.json']:
    (root / target).write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
print(f'{len(rows)} canonical screen templates generated from application code.')
