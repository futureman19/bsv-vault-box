import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'barbados.blend'),use_scripts=False)
bpy.context.view_layer.update();objs=bpy.data.objects;lid=objs['Lid_Hinge'];counts={}
for pref,n in {'Fish / swept pectoral': 2, 'Fish / sleek body': 1, 'Fish / forked tail': 1, 'House / red pitched roof': 2, 'House / foundation block': 4, 'Surf / foam curl': 9}.items():
 hits=[o for o in objs if o.name.startswith(pref)];counts[pref]=len(hits);assert len(hits)==n and all(o.parent==lid for o in hits)
slab=objs['Lid / polished slab'];assert slab.dimensions.x>1.5*slab.dimensions.y;assert objs['Gold / cap'].data.materials[0].name=='Antique gold'
assert len([o for o in objs if o.name.startswith('Rum band /')])==4
body=objs['Fish / sleek body'];water=objs['Surf / water'];bot=min((body.matrix_world@Vector(v)).z for v in body.bound_box);top=max((water.matrix_world@Vector(v)).z for v in water.bound_box);assert bot-top>.3;counts['fish_body_clearance']=bot-top
(R/'theme-check.json').write_text(json.dumps(counts,indent=2));print(counts)
