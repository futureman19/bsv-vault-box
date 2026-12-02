import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent;bpy.ops.wm.open_mainfile(filepath=str(R/'palestine.blend'),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge']
def group(s):return [o for o in O if o.name.startswith(s)]
def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
groups={'Body /':4,'Flag band /':16,'Keffiyeh /':4,'Tatreez /':4,'Foot / brass':4,'Hill /':4,'Olive / trunk':5,'Olive / canopy':5,'House /':18};counts={s:len(group(s)) for s in groups};assert counts==groups,counts
assert all(o.parent==lid for o in O if o.name.startswith(('Hill','Olive','House')))
# Olive trunks rooted on terrace surfaces above the slab top (1.978), within the lid footprint.
for o in group('Olive / trunk'):
 v=min(verts(o),key=lambda p:p.z);assert 2.0<v.z<2.6 and abs(v.x)<1.83 and abs(v.y)<1.17
# One stepped heightfield: real relief, and every vertex inside the lid aperture.
h=group('Hill / terraced heightfield')[0];hv=verts(h)
depth=max(v.z for v in hv)-min(v.z for v in hv);assert depth>.3
assert max(abs(v.x) for v in hv)<1.87 and max(abs(v.y) for v in hv)<1.16
# Canopies clear the lid slab and stay inside the aperture.
for o in group('Olive / canopy'):
 cv=verts(o)
 assert min(v.z for v in cv)>2.02 and max(v.z for v in cv)<2.95
 assert max(abs(v.x) for v in cv)<1.80 and max(abs(v.y) for v in cv)<1.15
(R/'theme-check.json').write_text(json.dumps(dict(counts=counts,all_ornaments_lid_owned=True,trunk_roots_on_terraces=True,hill_depth_range=depth,heightfield_inside_lid=True),indent=2));print('THEME PASS')
