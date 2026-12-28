from pathlib import Path
import bpy, math, sys
base=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(base/'Fold21.blend'),load_ui=False,use_scripts=False)
s=bpy.context.scene
s.render.use_stamp_filename=False
for v,(key,angle) in enumerate([('hero',0),('inside',-94),('detail',0),('back',0)],1):
    if '--' in sys.argv and key not in sys.argv[sys.argv.index('--')+1:]: continue
    s.camera=next(obj for obj in s.objects if obj.type=='CAMERA' and obj.name.startswith(f'{v:02} |'))
    s.objects['CTRL Door'].rotation_euler.z=math.radians(angle)
    bpy.context.view_layer.update()
    s.render.filepath=str(base/(key+'.png'))
    s.cycles.samples=48
    bpy.ops.render.render(write_still=True)

