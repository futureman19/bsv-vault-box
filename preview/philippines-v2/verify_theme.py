import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'philippines.blend'),use_scripts=False);bpy.context.view_layer.update();lid=bpy.data.objects['Lid_Hinge'];counts={}
for prefix,n,moving in [('Jeepney / tyre',4,True),('Jeepney / grille rib',7,True),('Jeepney / chrome roof',1,True),('Sinulog / pierced plume',13,True),('Sinulog / confetti',14,True),('Chrome / curled vine',40,False),('Brass / stepped foot',4,False)]:
 objs=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(objs)==n and all((o.parent==lid)==moving for o in objs),(prefix,len(objs));counts[prefix]=len(objs)
assert not any(o.name.startswith(('Paddy','Terrace')) for o in bpy.data.objects);assert bpy.data.objects['Capiz / front rear'].active_material.name.startswith('Capiz');dep=bpy.context.evaluated_depsgraph_get();wheel=bpy.data.objects['Jeepney / tyre'];bottom=min((wheel.matrix_world@Vector(co)).z for co in wheel.bound_box);assert abs(bottom-1.978)<.01,bottom
(R/'theme-check.json').write_text(json.dumps(dict(counts=counts,tire_bottom=bottom,lid_top=1.978,old_relief_removed=True),indent=2))
