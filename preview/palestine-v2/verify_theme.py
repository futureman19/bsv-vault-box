import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent;bpy.ops.wm.open_mainfile(filepath=str(R/'palestine.blend'),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge']
def group(s):return [o for o in O if o.name.startswith(s)]
def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
groups={'Body /':4,'Flag band /':12,'Keffiyeh /':30,'Tatreez /':24,'Foot / brass':4,'Ground /':1,'Terrace / soil':4,'Terrace / wall':4,'Hills /':1,'Olive / trunk':5,'Olive / canopy':15,'House /':4};counts={s:len(group(s)) for s in groups};assert counts==groups,counts
assert all(o.parent==lid for o in O if o.name.startswith(('Terrace','Olive','House','Ground','Hills')))
# Olive trunks rooted on terrace surfaces above the slab top (1.978), within the lid footprint.
for o in group('Olive / trunk'):
 v=min(verts(o),key=lambda p:p.z);assert 2.0<v.z<2.6 and abs(v.x)<1.83 and abs(v.y)<1.17
# Terraces hold real depth: soil tops step up toward the rear.
tops=sorted(max(v.z for v in verts(o)) for o in group('Terrace / soil'));assert tops[-1]-tops[0]>.3
(R/'theme-check.json').write_text(json.dumps(dict(counts=counts,all_ornaments_lid_owned=True,trunk_roots_on_terraces=True,terrace_depth_range=tops[-1]-tops[0]),indent=2));print('THEME PASS')
