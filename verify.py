"""Run with blender -b --factory-startup --disable-autoexec --python-exit-code 2 -P verify.py."""
from pathlib import Path
import bpy, json, math
from collections import Counter
from mathutils import Vector

base=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(base/'Fold21.blend'),load_ui=False,use_scripts=False)
s=bpy.context.scene
obj=s.objects
data=bpy.data
require=lambda name: obj[name]
stats={'version':bpy.app.version_string,'objects':len(obj),'mesh_objects':sum(x.type=='MESH' for x in obj),
       'collections':len(data.collections),'materials_in_use':sum(m.users>0 for m in data.materials),
       'cameras':len(data.cameras),'modifiers':dict(Counter(m.type for o in obj for m in o.modifiers))}
paths=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if p]
assert not paths and not data.libraries, 'Unexpected linked data'
stats['external_files']=len(paths)
assert stats['mesh_objects']>190 and len(data.cameras)==4
assert not [i for i in data.images if i.source=='FILE' and not i.packed_file]
assert not [o for o in obj if o.animation_data and o.animation_data.action]
assert all(m.use_nodes for m in data.materials if m.users)
for name in ['10 | Clear borosilicate','11 | Solar screen','03 | Satin nickel','01 | Spruce enamel']:
    assert data.materials[name].users>0
assert {m.type for m in obj['Jacket | enamel wrap'].modifiers}>={'BOOLEAN','BEVEL','WEIGHTED_NORMAL'}
assert len([x for x in obj if x.name.startswith('Dial grip ')])==80
assert len([x for x in obj if x.name.startswith('Caster ') and 'acetal' in x.name])==3
assert len([x for x in obj if x.name.startswith('Digit ')])==28
assert all(obj[name].parent==obj['CTRL Door'] for name in ('Door | smoked glass','Door | inner shield','Screen | horizontal wire','Screen | vertical wire'))
for o in obj:
    if o.type=='MESH':
        assert all(abs(a-1)<1e-6 for a in o.scale), o.name
        assert len(o.data.polygons)>0,o.name
        if not o.hide_render: assert len(o.data.materials)>0, o.name
for m in ['CTRL Door','CTRL Timer','CTRL Platter']:
    assert require(m).type=='EMPTY' and len(obj[m].children)>4
door=obj['CTRL Door'];handle=obj['Pull | handpiece']
tray=obj['Platter | toughened glass']
light=obj['Oven | service light'].data
assert handle.parent==door and tray.parent==obj['CTRL Platter']
def update():
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()
def position(o):return o.matrix_world.translation.copy()
update()
tray_origin=position(tray)
opening=[]
for value,expected in [(0,0),(-94,-94),(-128,-105),(18,0),(0,0)]:
    door.rotation_euler.z=math.radians(value)
    deps=update()
    deg=math.degrees(door.evaluated_get(deps).matrix_world.to_euler().z)
    lamp=light.evaluated_get(deps).energy
    assert abs(deg-expected)<.001,(value,deg)
    assert (position(tray)-tray_origin).length<1e-7
    assert abs(lamp-(0 if expected==0 else .55))<.001,lamp
    opening.append(dict(requested_deg=value,actual_deg=round(deg,3),lamp_W=round(lamp,3),
                        grip_center_mm=[round(a*1000,3) for a in position(handle)]))
stats['door_test']=opening
def count(o):
    return len(o.evaluated_get(update()).data.polygons)
housing=obj['Jacket | enamel wrap']
def openings():
    """Ray samples hit the channel walls on solid areas but pass through every slot centre."""
    evaluated=housing.evaluated_get(update())
    def clear(pos,ray):
        start=evaluated.matrix_world.inverted()@(Vector(pos)*.001)
        return not evaluated.ray_cast(start,Vector(ray),distance=.012)[0]
    side=[clear((254,86,168+j*9.8),(-1,0,0)) for j in range(9)]
    top=[clear((-130+j*86,109-i*8,288),(0,0,-1)) for i in range(8) for j in range(4)]
    assert not any(clear((254,86,172.9+j*9.8),(-1,0,0)) for j in range(8))
    assert not any(clear((-130+j*86,105-i*8,288),(0,0,-1)) for i in range(7) for j in range(4))
    assert abs(housing.dimensions.x-.5)<.00001
    return [sum(side),sum(top)]
vent=obj['CUT side vents'].modifiers['Nine exhaust slots']
assert vent.count==9
p1=count(housing)
tests=[openings()]
vent.count=7
p2=count(housing)
tests.append(openings())
vent.count=9
p3=count(housing)
tests.append(openings())
assert tests==[[9,32],[7,32],[9,32]],tests
stats['side_and_top_through_slots']=tests
assert p1==p3 and p2<p1,(p1,p2,p3)
stats['housing_faces_for_9_7_9_side_slots']=[p1,p2,p3]
control=obj['CTRL Platter']
key=obj['Platter | registration key 0']
before=position(key)
control.rotation_euler.z=math.pi/2
update()
travel=(position(key)-before).length*1000
assert abs(travel-119*math.sqrt(2))<.005
stats['quarter_turn_key_displacement_mm']=round(travel,3)
stats['verdict']='PASS'
print(json.dumps(stats,ensure_ascii=True,indent=2))
if '--write' in __import__('sys').argv:
    (base/'checks.json').write_text(json.dumps(stats,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')
