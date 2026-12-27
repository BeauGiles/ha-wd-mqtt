"""Stubbed Home Assistant tests. Run with: python3 tests/test_integration.py"""

import asyncio, sys, types, re, importlib, datetime as D
from pathlib import Path

ROOT = str(Path(__file__).parents[1] / "custom_components")
from dataclasses import dataclass
def mod(n, **kw):
    m=types.ModuleType(n); m.__dict__.update(kw); sys.modules[n]=m; return m
class Names:
    def __getattr__(s,n): return {'MEASUREMENT':'measurement','TOTAL_INCREASING':'total_increasing','SENSOR':'sensor','BINARY_SENSOR':'binary_sensor','WEATHER':'weather','BUTTON':'button','MEASUREMENT_ANGLE':'measurement_angle'}.get(n,n.lower())
@dataclass(frozen=True, kw_only=True)
class Desc:
    key:str; name:str=None; icon:str=None; native_unit_of_measurement:str=None; state_class:str=None; device_class:str=None; entity_registry_enabled_default:bool=True
last={}
class Ent:
    hass=None
    available=property(lambda s:s._attr_available)
    def async_write_ha_state(s): pass
    async def async_added_to_hass(s): pass
    async def async_get_last_state(s): return last.get('state')
    async def async_get_last_sensor_data(s): return last.get('data')
subs=[]; publish=[]
async def sub(h,t,f):
    subs.append((t,f))
    for topic,payload in publish: f(types.SimpleNamespace(topic=topic,payload=payload))
    return lambda:None
async def wait(h): return True
mqtt=mod('homeassistant.components.mqtt',async_subscribe=sub,async_wait_for_mqtt_client=wait,ReceiveMessage=object)
now=D.datetime(2026,12,27,15,30,tzinfo=D.timezone.utc)
removed=[]; known=[]
reg=types.SimpleNamespace(async_remove=removed.append,async_get_entity_id=lambda *a:None)
mod('homeassistant'); mod('homeassistant.components',mqtt=mqtt)
mod('homeassistant.components.sensor',RestoreSensor=Ent,SensorEntityDescription=Desc,SensorStateClass=Names(),SensorDeviceClass=Names())
mod('homeassistant.components.weather',WeatherEntity=Ent)
class Flow:
    def __init_subclass__(c,**k): pass
    def _async_current_entries(s): return []
    def async_show_form(s,**k): return k
mod('voluptuous',Schema=lambda d:d,Required=lambda k,**kw:(k,kw.get('default')),Optional=lambda k,**kw:k,In=lambda x:x)
mod('homeassistant.config_entries',ConfigEntry=object,ConfigFlow=Flow,ConfigFlowResult=object)
mod('homeassistant.const',CONF_NAME='name',Platform=Names())
mod('homeassistant.core',HomeAssistant=object,callback=lambda f:f)
class HAError(Exception): pass
mod('homeassistant.exceptions',ConfigEntryNotReady=Exception,HomeAssistantError=HAError)
er=mod('homeassistant.helpers.entity_registry',async_get=lambda h:reg,async_entries_for_config_entry=lambda r,i:known)
mod('homeassistant.helpers',entity_registry=er)
mod('homeassistant.helpers.device_registry',DeviceInfo=dict)
mod('homeassistant.helpers.entity_platform',AddEntitiesCallback=object)
timers=[]
mod('homeassistant.helpers.event',async_track_time_interval=lambda h,f,i:timers.append(f) or (lambda:None))
mod('homeassistant.helpers.sun',is_up=lambda h:True)
dt=types.SimpleNamespace(now=lambda:now)
mod('homeassistant.util',slugify=lambda s:re.sub(r'[^a-z0-9]+','_',s.lower()),dt=dt)
pkg=mod('weather_display_mqtt'); pkg.__path__=[ROOT+'/weather_display_mqtt']
S=importlib.import_module('weather_display_mqtt.sensor'); W=importlib.import_module('weather_display_mqtt.weather')
C=importlib.import_module('weather_display_mqtt.config_flow'); importlib.import_module('weather_display_mqtt')
H=importlib.import_module('weather_display_mqtt.station')
entry=types.SimpleNamespace(entry_id='e',data={'prefix':'wd','station_id':'CW1234','name':'WD','temperature_unit':'°C'},async_on_unload=lambda f:None)
def item(u): return types.SimpleNamespace(unique_id=u,domain='sensor',entity_id='sensor.'+u)
known[:]=[item('e_custom_date'),item('e_custom_mine'),item('e_temperature'),item('e_symbol'),item('e_forecast')]
added=[]
entry.runtime_data=H.Station('wd')
asyncio.run(S.async_setup_entry(None,entry,added.extend))
assert removed==['sensor.e_custom_date','sensor.e_symbol','sensor.e_forecast'],removed
assert sorted(e.entity_description.key for e in added)==['custom_mine','temperature']
send=entry.runtime_data.received
def msg(f,t,p): f(types.SimpleNamespace(topic='wd/'+t,payload=p))
msg(send,'date','wd{ 27/12/2026 }'); msg(send,'time','wd{ 3:12 PM }'); msg(send,'temp','wd{ 30.0 }')
by={e.entity_description.key:e for e in added}
assert by['last_updated']._attr_native_value==D.datetime(2026,12,27,15,12,tzinfo=D.timezone.utc)
# expiry
t=by['temperature']; entry.runtime_data.tick(); assert t._attr_available
t._heard-=301; entry.runtime_data.tick(); assert not t._attr_available and by['date']._attr_available
msg(send,'temp','wd{ 31.0 }'); assert t._attr_available
# restore
def fresh(): return S.WeatherDisplaySensor(entry,S.SENSORS[0],{})
data=types.SimpleNamespace(native_value=22.5,native_unit_of_measurement='°C')
for state,ok in (('22.5',True),('unavailable',False)):
    last.update(state=types.SimpleNamespace(state=state,attributes={}),data=data)
    e=fresh(); asyncio.run(e.async_added_to_hass()); assert e._attr_available is ok
e=fresh(); e.handle('40'); asyncio.run(e.async_added_to_hass()); assert e._attr_native_value==40
# weather
entry.runtime_data=H.Station('wd')
w=[]; asyncio.run(W.async_setup_entry(None,entry,w.extend)); send=entry.runtime_data.received
msg(send,'humidity','wd{ 40 }'); assert not w
for t_,p in (('temp','wd{ 31.0 }'),('symbol','wd{ 34 }'),('wind_speed','wd{ 12 }'),('baro','wd{ 1010 hPa }')): msg(send,t_,p)
x=w[0]; assert (x.entity_id,x.condition,x._attr_native_temperature,x._attr_humidity,x._attr_native_pressure)==('weather.cw1234','cloudy',31.0,40,1010)
msg(send,'gust_hour','wd{ 37 }'); assert x._attr_native_wind_gust_speed==37
x._heard-=301; entry.runtime_data.tick(); assert not x._attr_available
# prefix suggestion
publish[:]=[('home/temp','{"a":1}'),('wx/temp','wx{ 3 }')]
f=C.WeatherDisplayConfigFlow(); f.hass=None
form=asyncio.run(f.async_step_user()); assert ('prefix','wx') in form['data_schema'],form
publish[:]=[]
wf=asyncio.wait_for
async def quick(a,t): return await wf(a,0.05)
C.asyncio.wait_for=quick
assert ('prefix','wd') in asyncio.run(f.async_step_user())['data_schema']
by={}; added.clear(); known[:]=[]
entry.runtime_data=H.Station('wd')
asyncio.run(S.async_setup_entry(None,entry,added.extend)); send=entry.runtime_data.received
msg(send,'forecast','wd{ Dry }'); msg(send,'symbol','wd{ 5 }'); msg(send,'date','wd{ 27/12/2026 }'); msg(send,'time','wd{ 15:12 }')
by={e.entity_description.key:e for e in added}
assert 'symbol' not in by and 'forecast' not in by and 'custom_symbol' not in by and by['conditions'].extra_state_attributes=={'symbol':5}
assert not by['date'].entity_description.entity_registry_enabled_default and not by['last_updated'].entity_description.entity_registry_enabled_default
assert by['last_updated']._attr_native_value.minute==12
last.update(state=types.SimpleNamespace(state='Dry',attributes={'symbol':34}),data=types.SimpleNamespace(native_value='Dry',native_unit_of_measurement=None))
c=S.WeatherDisplaySensor(entry,next(d for d in S.SENSORS if d.key=='conditions'),{}); asyncio.run(c.async_added_to_hass()); assert c.extra_state_attributes=={'symbol':34}
# wind chill rename
ids={d.key:d for d in S.SENSORS}
assert {'wind_chill','today_min_wind_chill','today_max_wind_chill'}<=set(ids) and {'windchill','max_windchill','min_windchill'}<=S._RETIRED
assert ids['today_max_wind_chill'].state_class is None and ids['wind_chill'].state_class=='measurement'
# receiving data
mod('homeassistant.components.binary_sensor',BinarySensorEntity=Ent,BinarySensorDeviceClass=Names())
sys.modules['homeassistant.const'].EntityCategory=Names()
B=importlib.import_module('weather_display_mqtt.binary_sensor')
entry.runtime_data=H.Station('wd')
b=[]; asyncio.run(B.async_setup_entry(None,entry,b.extend)); send=entry.runtime_data.received; r=b[0]
assert r.entity_id=='binary_sensor.cw1234_receiving_data' and r._attr_is_on is None
entry.runtime_data.tick(); assert r._attr_is_on is None
r._heard-=301; entry.runtime_data.tick(); assert r._attr_is_on is False
msg(send,'temp','wd{ 3 }'); assert r._attr_is_on is True
r._heard-=301; entry.runtime_data.tick(); assert r._attr_is_on is False
# raining, from daily rain going up
entry.runtime_data=H.Station('wd')
b=[]; asyncio.run(B.async_setup_entry(None,entry,b.extend)); send=entry.runtime_data.received
msg(send,'temp','wd{ 20 }'); assert len(b)==1
msg(send,'rain_day','wd{ 1.0 mm }'); wet=b[1]
assert wet.entity_id=='binary_sensor.cw1234_raining' and wet._attr_available and wet._attr_is_on is False
msg(send,'rain_day','wd{ 1.0 mm }'); assert wet._attr_is_on is False
msg(send,'rain_day','wd{ 1.2 mm }'); assert wet._attr_is_on is True
wet._rained-=899; entry.runtime_data.tick(); assert wet._attr_is_on is True
wet._rained-=2; entry.runtime_data.tick(); assert wet._attr_is_on is False
msg(send,'rain_day','wd{ 0.0 mm }'); assert wet._attr_is_on is False
msg(send,'rain_day','wd{ 0.2 mm }'); assert wet._attr_is_on is True
wet._heard-=301; entry.runtime_data.tick(); assert not wet._attr_available
wet._rained-=901; wet._attr_is_on=False
msg(send,'rain_day','wd{ 5.0 mm }'); assert wet._attr_available and wet._attr_is_on is False
# comes back after a restart, before any rain message
reg.async_get_entity_id=lambda *a:'binary_sensor.cw1234_raining'
b=[]; entry.runtime_data=H.Station('wd'); asyncio.run(B.async_setup_entry(None,entry,b.extend)); assert len(b)==2 and not b[1]._attr_available
reg.async_get_entity_id=lambda *a:None
print('raining ok')
# diagnostics
def redact(d,k): return {a:('**REDACTED**' if a in k else (redact(v,k) if isinstance(v,dict) else v)) for a,v in d.items()}
mod('homeassistant.components.diagnostics',async_redact_data=redact)
import importlib.util as U
I=types.ModuleType('weather_display_mqtt.init_mod'); I.__package__='weather_display_mqtt'
async def fwd(e,p): pass
exec(compile(open(ROOT+'/weather_display_mqtt/__init__.py').read(),'init','exec'),I.__dict__)
h=types.SimpleNamespace(config_entries=types.SimpleNamespace(async_forward_entry_setups=fwd))
count=len(subs); asyncio.run(I.async_setup_entry(h,entry)); send=subs[-1][1]; assert len(subs)==count+1
msg(send,'temp','wd{ 3 }'); msg(send,'station','wd{ Somewhere_(CW1234) }')
G=importlib.import_module('weather_display_mqtt.diagnostics')
out=asyncio.run(G.async_get_config_entry_diagnostics(None,entry))
assert out['messages']['temp']['payload']=='wd{ 3 }' and 'CW1234' not in str(out),out
by={}; a2=[]; known[:]=[item('e_max_temp_time'),item('e_high_baro_time')]; removed.clear()
entry.runtime_data=H.Station('wd')
asyncio.run(S.async_setup_entry(None,entry,a2.extend)); send=entry.runtime_data.received
assert removed==['sensor.e_max_temp_time','sensor.e_high_baro_time'],removed
msg(send,'max_temp_time','wd{ 15:07 }'); msg(send,'max_temp','wd{ 32 }'); msg(send,'high_baro','wd{ 1014 hPa }'); msg(send,'high_baro_time','wd{ 08:46 }'); msg(send,'temp','wd{ 30 }')
by={e.entity_description.key:e for e in a2}
assert set(by)=={'today_max_temperature','high_baro','temperature'},set(by)
assert by['today_max_temperature'].extra_state_attributes=={'time':'15:07'} and by['high_baro'].extra_state_attributes=={'time':'08:46'}
assert by['temperature'].extra_state_attributes is None
assert all(v in {d.key for d in S.SENSORS} for v in S._TIMES.values())
last.update(state=types.SimpleNamespace(state='32',attributes={'time':'14:00'}),data=types.SimpleNamespace(native_value=32,native_unit_of_measurement='°C'))
c=S.WeatherDisplaySensor(entry,next(d for d in S.SENSORS if d.key=='today_max_temperature'),{}); asyncio.run(c.async_added_to_hass()); assert c.extra_state_attributes=={'time':'14:00'}
print('record times ok')
removed.clear()
print('wind chill, receiving data and diagnostics ok')
print('cleanup, timestamp, expiry, restore, weather and prefix ok')
# wind direction, off by default
ids={d.key:d for d in S.SENSORS}
assert (ids['wind_degrees'].device_class,ids['wind_degrees'].state_class)==('wind_direction','measurement_angle')
assert all(not ids[k].entity_registry_enabled_default for k in ('sunrise','sunset','moonrise','moonset'))
assert all(ids[k].state_class=='measurement' for k in ('today_max_temperature','today_min_temperature','wind_gust_last_hour','wind_gust_last_day','yesterday_rain'))
# remove unused sensors
known[:]=[]; removed.clear(); a3=[]; st=entry.runtime_data=H.Station('wd')
asyncio.run(S.async_setup_entry(None,entry,a3.extend))
for t_,p in (('temp','wd{ 30 }'),('uv','wd{ 3 }'),('date','wd{ 27/12/2026 }')): msg(st.received,t_,p)
by={e.entity_description.key:e for e in a3}
by['temperature'].hass=by['uv_index'].hass=object()
def refused():
    try: st.remove_unused()
    except HAError: return True
    return False
assert refused() and not removed
st._since-=301; by['uv_index']._heard-=301; by['date']._attr_available=False; st.tick(); st.remove_unused()
assert removed==[by['uv_index'].entity_id],removed
msg(st.received,'uv','wd{ 2 }'); assert sum(e.entity_description.key=='uv_index' for e in a3)==2
st._last-=301; assert refused()
msg(st.received,'temp','wd{ 30 }'); assert refused()
print('wind direction, gusts and unused sensors ok')
