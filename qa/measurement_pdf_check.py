"""Export two synthetic measurement PDFs from disposable test fixtures."""
import argparse
import json
import os
from pathlib import Path
import sys
import subprocess
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/navigation-measurement/pdf'
OUT.mkdir(parents=True,exist_ok=True)
connection=json.loads((ROOT/'output/application-audit/postgres-connection.json').read_text())
assert str(connection['port'])=='62691'
os.environ['DATABASE_URL']=connection['url']
os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'backend'))
import django
django.setup()
from pypdf import PdfReader
from quotations.test_measurement_pdf_layout import MeasurementPdfLayoutTests
from quotations.professional_pdf import build_measurement_pdf
from quotations.models import MeasurementOpening
from qa.application_audit_run import backend_tests
class ExportMeasurementPdfs(MeasurementPdfLayoutTests):
 def text(self):
  if self._testMethodName=='test_only_deductions_have_separate_explanation_and_original_data_remains':
   wall=self.property.measurement_surfaces.filter(surface_type='WALL').first()
   for index in range(16):
    MeasurementOpening.objects.create(surface=wall,opening_type='OTHER',name=f'Reference {index+1}: long saved opening name used to check table wrapping across pages',width='1.25',height='1.50',deduction_mode='IGNORE')
  pdf=build_measurement_pdf(self.property)
  name='adjusted-measurement.pdf' if 'only_deductions' in self._testMethodName else 'clamped-fractional-measurement.pdf'
  (OUT/name).write_bytes(pdf.getvalue())
  return '\n'.join(page.extract_text() for page in PdfReader(pdf).pages)
if __name__=='__main__':
 labels=['__main__.ExportMeasurementPdfs.test_only_deductions_have_separate_explanation_and_original_data_remains','__main__.ExportMeasurementPdfs.test_deduction_explanation_limits_affected_surface_to_zero', 'quotations.test_measurement_pdf_layout', 'quotations.test_measurement_legacy_reads', 'quotations.test_combined_measurements']
 result=backend_tests(argparse.Namespace(name='pdf_refinement',normal_hashing=False,labels=labels,verbosity=2,keepdb=True))
 if result == 0:
  # Keep rendering dependencies separate from the application's environment.
  render_code = """
import json, sys
from pathlib import Path
import pymupdf
out=Path(sys.argv[1])
results=[]
for name in ('adjusted-measurement', 'clamped-fractional-measurement'):
 for stale in out.glob(name+'-page-*.png'):
  stale.unlink()
 with pymupdf.open(out/(name+'.pdf')) as doc:
  for index,page in enumerate(doc):
   page.get_pixmap(dpi=120).save(out/f'{name}-page-{index+1}.png')
  results.append({'file':name+'.pdf','pages':len(doc)})
(out/'render-result.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results))
"""
  result=subprocess.run([str(ROOT/'backend/.qa-venv/Scripts/python.exe'),'-c',render_code,str(OUT)],check=False).returncode
 raise SystemExit(result)
