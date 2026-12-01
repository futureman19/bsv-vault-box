import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent;bpy.ops.wm.open_mainfile(filepath=str(R/'canada.blend'),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get()
def group(s):return [o for o in O if o.name.startswith(s)]
def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
groups={'Fir trunk':17,'Fir crown':17,'Moose walking leg':4,'Moose hoof':4,'Moose antler palm':2,'Moose antler tine':8,'Rider broad hat brim':1,'Rider red jacket':1,'Ridge / folded':1,'Water / blue lake':1,'Maple leaf / brass':4,'Foot / brass':4,'Stripe /':4};counts={s:len(group(s)) for s in groups};assert counts==groups
assert all(o.parent==lid for o in O if o.name.startswith(('Fir','Moose','Rider','Ridge','Water','Glade','Maple leaf')));heights=[max(v.z for v in verts(o))-1.978 for o in group('Fir crown')];assert max(heights)-min(heights)>.25
# World-space root vertex extrema against the known uniform slab top.
for o in group('Fir trunk'):
 v=min(verts(o),key=lambda p:p.z);assert 1.970<v.z<1.978 and abs(v.x)<1.83 and abs(v.y)<1.17
assert O['Water / blue lake'].matrix_world.translation.y>O['Moose barrel'].matrix_world.translation.y
(R/'theme-check.json').write_text(json.dumps(dict(counts=counts,tree_height_range=[min(heights),max(heights)],all_ornaments_lid_owned=True,roots_within_slab_top=True),indent=2));print('THEME PASS')
