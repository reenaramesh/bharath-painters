"""Rehearse actual schedule migrations in a disposable SQLite database."""
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.update(DJANGO_SETTINGS_MODULE='config.settings',PYTHON_DOTENV_DISABLED='1',
    DJANGO_DEBUG='true',RENDER='false',DATABASE_URL='sqlite:///:memory:',
    DJANGO_SECRET_KEY='disposable-schedule-migration-key-not-production',
    AUTH_EMAIL_ENABLED='false',BREVO_API_KEY='',BREVO_LIVE_ENABLED='false',EMAIL_PROVIDER='DJANGO')
import django
django.setup()
from django.core.management import call_command
from django.db import connection

call_command('migrate','jobs','0043_schedule_line_progress',interactive=False,verbosity=0)
assert 'jobs_workschedulerework' not in connection.introspection.table_names()
call_command('migrate','jobs','0044_workschedulerework',interactive=False,verbosity=0)
assert 'jobs_workschedulerework' in connection.introspection.table_names()
call_command('makemigrations','jobs',check=True,dry_run=True,verbosity=1)
call_command('migrate','jobs','0043_schedule_line_progress',interactive=False,verbosity=0)
assert 'jobs_workschedulerework' not in connection.introspection.table_names()
call_command('migrate','jobs','0044_workschedulerework',interactive=False,verbosity=0)
print('PASS: real migrations apply, reverse and reapply; jobs models have no migration drift.')
