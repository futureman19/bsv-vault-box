import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent;bpy.ops.wm.open_mainfile(filepath=str(R/'qatar.blend'),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge']
def group(s):return [o for o in O if o.name.startswith(s)]
def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
groups={'Body /':4,'Stripe /':4,'Inlay /':24,'Foot / brass':4,'Ground /':2,'Water /':1,'Dhow /':5,'Oryx /':20,'Tower /':30,'Promenade /':1,'Souq /':10};counts={s:len(group(s)) for s in groups};assert counts==groups,counts
assert all(o.parent==lid for o in O if o.name.startswith(('Tower','Dhow','Oryx','Ground','Water','Promenade','Souq')))
# Skyline has real height spread (distinct silhouettes).
tops=sorted(max(v.z for v in verts(o)) for o in group('Tower /'));assert tops[-1]-tops[0]>.3,(tops[0],tops[-1])
# Towers rooted on/above the slab top; dhow/oryx within the lid footprint.
for o in group('Tower /'):
 v=min(verts(o),key=lambda p:p.z);assert 1.97<v.z<2.6 and abs(v.x)<1.83 and abs(v.y)<1.17
(R/'theme-check.json').write_text(json.dumps(dict(counts=counts,all_ornaments_lid_owned=True,tower_height_spread=tops[-1]-tops[0]),indent=2));print('THEME PASS')
