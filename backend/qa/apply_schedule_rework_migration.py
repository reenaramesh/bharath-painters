"""Apply only the additive rework table to workspace SQLite, retaining a backup."""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
os.environ['AUTH_EMAIL_ENABLED']='false'
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

database=settings.DATABASES['default']
path=Path(database['NAME']).resolve()
if database['ENGINE']!='django.db.backends.sqlite3' or path!=(root/'backend/db.sqlite3').resolve() or not path.is_file():
    raise SystemExit('Refusing changes outside the workspace SQLite database.')
target=('jobs','0044_workschedulerework')
plan=MigrationExecutor(connection).migration_plan([target])
if any((migration.app_label,migration.name)!=target or backwards for migration,backwards in plan):
    raise SystemExit('Refusing unrelated or reverse migrations.')

def snapshot():
    with sqlite3.connect(path) as database:
        tables=[row[0] for row in database.execute("SELECT name FROM sqlite_master WHERE type='table' AND (name LIKE 'jobs_%' OR name LIKE 'quotations_%') AND name!='jobs_workschedulerework' ORDER BY name")]
        result={}
        for table in tables:
            identifier=table.replace('"','""')
            rows=database.execute(f'SELECT * FROM "{identifier}" ORDER BY rowid').fetchall()
            result[table]=hashlib.sha256(json.dumps(rows,default=str,separators=(',',':')).encode()).hexdigest()
        return result

before=snapshot()
if plan:
    folder=root/'backend/.qa-temp'
    folder.mkdir(exist_ok=True)
    backup=folder/f'pre-schedule-rework-{datetime.now():%Y%m%d-%H%M%S}.sqlite3'
    with sqlite3.connect(path) as source,sqlite3.connect(backup) as copy:
        source.backup(copy)
    call_command('migrate','jobs',target[1],interactive=False,verbosity=1)
    print(f'Backup retained at {backup}')
assert before==snapshot(),'Existing business tables changed; inspect the retained backup.'
print(f'PASS: additive local rework table ready; {len(before)} existing business tables unchanged.')
