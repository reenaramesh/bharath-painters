import os, sys, json
from pathlib import Path
from types import SimpleNamespace
from decimal import Decimal
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from quotations.specification_validation import validate_grouped_specifications
from quotations.pricing import calculate_pricing
data = json.loads((Path(__file__).parent / 'painting-items/payload.json').read_text())
surfaces = [SimpleNamespace(id=row['id'], pk=row['id'], room_id=row['room'], work_area=row['work_area'], surface_type=row['surface_type'], area_group_name=row.get('area_group_name',''), name=row.get('name',''), net_area=Decimal(str(row['net_area']))) for row in data['measurement']['surfaces']]
class Sources:
    def select_related(self,*args): return self
    def prefetch_related(self,*args): return self
    def all(self): return surfaces
record = SimpleNamespace(id=7,version=2,surfaces=Sources())
validate_grouped_specifications(data['items'],record)
items = [{**row,'amount':Decimal(str(row['quantity'])) * Decimal(str(row['rate']))} for row in data['items']]
assert calculate_pricing(items, {'gst_mode':'NO_GST'})['grand_total'] == Decimal('11600.00')
print('Actual grouped backend validator and Decimal pricing accept mixed Interior/Exterior, texture and null-room exterior payloads; no database writes.')
