import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent;bpy.ops.wm.open_mainfile(filepath=str(R/'costa-rica.blend'),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get()
def group(s):return [o for o in O if o.name.startswith(s)]
def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
groups={'Canopy heart bough':1,'Sloth hooked limb':4,'Sloth curved claw':12,'Sloth eye mask':2,'Canopy lance leaf':56,'Volcano fluted cone':1}
counts={s:len(group(s)) for s in groups};assert counts==groups
from mathutils.bvhtree import BVHTree
def tree(o):return BVHTree.FromPolygons(verts(o),[tuple(f.vertices) for f in o.data.polygons])
bough=tree(O['Canopy heart bough']);assert all(bough.overlap(tree(o)) for o in group('Sloth hooked limb'));assert tree(O['Lid / polished slab']).overlap(bough)
belly=verts(O['Sloth belly']);assert min(v.z for v in belly)>2.48
cone=verts(O['Volcano fluted cone']);assert min(v.z for v in cone[69:92])>max(v.z for v in cone[-23:])+.1
assert all(o.parent==lid for o in O if o.name.startswith(('Sloth','Canopy','Forest','Volcano')))
(R/'theme-check.json').write_text(json.dumps(dict(groups=counts,feature_geometry='PASS',lid_parentage='PASS'),indent=2));print('THEME PASS')
