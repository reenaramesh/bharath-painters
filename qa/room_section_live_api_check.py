"""Check the running localhost API using isolated test records, then remove them."""
import os, sys, json, uuid
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from accounts.models import BharathUser
from quotations.models import Area
from rest_framework_simplejwt.tokens import AccessToken

marker=uuid.uuid4().hex[:8]
user=None
master=None
try:
    user=BharathUser.objects.create_user(mobile='9'+str(int(uuid.uuid4().hex[:10],16))[-9:].zfill(9),role='CONTRACTOR',is_verified=True,verification_status='VERIFIED',first_name='Room Section QA')
    master=Area.objects.create(name=f'QA Section {marker}',created_by=user,painting_area='OTHER')
    token=str(AccessToken.for_user(user))
    url=f'http://127.0.0.1:5173/api/quotations/areas/{master.pk}/'
    def request(method,body=None):
        req=Request(url,data=json.dumps(body).encode() if body is not None else None,headers={'Authorization':f'Bearer {token}','Content-Type':'application/json'},method=method)
        try:
            with urlopen(req,timeout=15) as response: return json.load(response)
        except HTTPError as error:
            detail=error.read().decode()[:400]
            raise RuntimeError(f'Running API returned HTTP {error.code}: {detail}') from None
    before=request('GET')
    print(f"Running API before edit: section={before.get('painting_area','FIELD_MISSING')}")
    saved=request('PATCH',{'name':master.name,'painting_area':'INTERIOR','is_active':True})
    reread=request('GET')
    master.refresh_from_db()
    print(f"Running API after edit: response={saved.get('painting_area','FIELD_MISSING')}, reload={reread.get('painting_area','FIELD_MISSING')}, database={master.painting_area}")
    assert saved.get('painting_area')=='INTERIOR'
    assert reread.get('painting_area')=='INTERIOR'
    assert master.painting_area=='INTERIOR'
    print('Localhost proxy -> running backend Edit PATCH -> reload -> database check passed.')
finally:
    if master is not None: Area.objects.filter(pk=master.pk,created_by=user,name=f'QA Section {marker}').delete()
    if user is not None: BharathUser.objects.filter(pk=user.pk,first_name='Room Section QA').delete()
    print('Isolated QA records removed. Existing room records were not changed.')
