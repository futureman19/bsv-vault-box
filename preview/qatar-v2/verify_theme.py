import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent;bpy.ops.wm.open_mainfile(filepath=str(R/'qatar.blend'),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge']
def group(s):return [o for o in O if o.name.startswith(s)]
def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
groups={'Body /':4,'Stripe /':4,'Inlay /':24,'Foot / brass':4,'Ground /':3,'Water /':1,'Dhow /':5,'Oryx /':22,'Tower /':41,'Promenade /':1,'Souq /':10};counts={s:len(group(s)) for s in groups};assert counts==groups,counts
assert all(o.parent==lid for o in O if o.name.startswith(('Tower','Dhow','Oryx','Ground','Water','Promenade','Souq')))
# The corniche hugs the skyline: each tower shaft stands within a kerb of the water.
wv=[v for o in group('Water /') for v in verts(o)]
shafts=['Tower / twisted glass shaft','Tower / torch column','Tower / cantilever core','Tower / slab wide','Tower / slab tall','Tower / pointed arch shaft','Tower / fanous drum']
shafts=[O[n] for n in shafts]
assert len(shafts)==7
for o in shafts:
 vs=verts(o)
 cx=sum(v.x for v in vs)/len(vs);cy=sum(v.y for v in vs)/len(vs)
 d=min(((cx-w.x)**2+(cy-w.y)**2)**.5 for w in wv)
 assert d<.30,(o.name,round(d,3))
# Skyline has real height spread (distinct silhouettes).
tops=sorted(max(v.z for v in verts(o)) for o in group('Tower /'));assert tops[-1]-tops[0]>.3,(tops[0],tops[-1])
# Tower shafts rooted on/above the slab top; every lid ornament inside the lid.
for o in shafts:
 v=min(verts(o),key=lambda p:p.z);assert 1.97<v.z<2.6 and abs(v.x)<1.83 and abs(v.y)<1.17
for o in O:
 if o.name.startswith(('Tower','Dhow','Oryx','Ground','Water','Promenade','Souq')):
  for vv in verts(o):
   assert abs(vv.x)<1.86 and abs(vv.y)<1.19,(o.name,round(vv.x,3),round(vv.y,3))
(R/'theme-check.json').write_text(json.dumps(dict(counts=counts,all_ornaments_lid_owned=True,tower_height_spread=tops[-1]-tops[0]),indent=2));print('THEME PASS')
