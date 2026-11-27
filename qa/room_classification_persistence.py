"""Focused local DB check. All synthetic records are rolled back."""
import os, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.db import transaction
from quotations.models import Area, Property, PropertyRoom, MeasurementSurface
from quotations.serializers import AreaSerializer, PropertyRoomSerializer
from quotations.views import AreaDetailView
from rest_framework.test import APIRequestFactory, force_authenticate

prop = Property.objects.first()
if not prop:
    raise RuntimeError('No local property available for rollback-only persistence check')
with transaction.atomic():
    master = Area.objects.create(name='QA Utility Classification',painting_area='INTERIOR',created_by=prop.contractor)
    factory = APIRequestFactory()
    request = factory.patch(f'/api/quotations/areas/{master.pk}/',{'name':master.name,'painting_area':'EXTERIOR','is_active':True},format='json')
    force_authenticate(request,user=prop.contractor)
    response = AreaDetailView.as_view()(request,pk=master.pk)
    assert response.status_code == 200, response.data
    assert response.data['painting_area'] == 'EXTERIOR'
    master.refresh_from_db()
    assert master.painting_area == 'EXTERIOR'
    request = factory.get(f'/api/quotations/areas/{master.pk}/')
    force_authenticate(request,user=prop.contractor)
    response = AreaDetailView.as_view()(request,pk=master.pk)
    assert response.status_code == 200 and response.data['painting_area'] == 'EXTERIOR'
    master.painting_area='INTERIOR';master.save(update_fields=['painting_area'])
    room = PropertyRoom.objects.create(property=prop,room_type=master,name='QA Utility Classification',painting_area='EXTERIOR',section='Original Section')
    room.refresh_from_db()
    assert room.painting_area == 'EXTERIOR'
    assert AreaSerializer(master).data['painting_area'] == 'INTERIOR'
    assert PropertyRoomSerializer(room).data['painting_area'] == 'EXTERIOR'
    surface = MeasurementSurface.objects.create(property=prop,room=room,work_area='EXTERIOR',surface_type='WALL',name='QA Wall',manual_area=110)
    update = PropertyRoomSerializer(room,data={'painting_area':'INTERIOR'},partial=True)
    assert update.is_valid(), update.errors
    update.save()
    room.refresh_from_db();surface.refresh_from_db()
    assert room.painting_area == 'INTERIOR'
    assert room.section == 'Original Section'
    assert surface.work_area == 'EXTERIOR'
    assert surface.net_area == 110
    update = PropertyRoomSerializer(room,data={'painting_area':'OTHER'},partial=True)
    assert update.is_valid(),update.errors
    update.save();room.refresh_from_db()
    assert room.painting_area == 'OTHER'
    invalid = PropertyRoomSerializer(room,data={'painting_area':'INVALID'},partial=True)
    assert not invalid.is_valid()
    transaction.set_rollback(True)
print('Actual authenticated master PATCH/GET and room/master serializer persistence, overrides, Others, validation and unchanged saved surface/section passed; synthetic records rolled back.')
