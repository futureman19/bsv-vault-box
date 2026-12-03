from pathlib import Path
import bpy,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/(R.name[:-3]+'.blend')),use_scripts=False);bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge']
def group(prefix):return [o for o in bpy.data.objects if o.name.startswith(prefix)]
def tree(o):return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[list(f.vertices) for f in o.data.polygons])
def ray(origin,direction):
 hit,loc,n,idx,o,m=bpy.context.scene.ray_cast(dep,Vector(origin),Vector(direction));return (o.name,loc.z) if hit else (None,None)
assert bpy.context.scene.render.threads==2
banks=group('Highveld / rolling');river,=group('River / valley');ledges=group('Gorge / split');assert not group('Arch /') and len(banks)==2 and len(ledges)==3
assert all(o.parent==lid for o in [river,*banks,*ledges]);assert all(any(tree(o).overlap(tree(b)) for b in banks) for o in ledges)
for f in river.data.polygons:
 c=river.matrix_world@f.center;assert ray((c.x,c.y,4),(0,0,-1))[0]==river.name
out=dict(rolling_banks=len(banks),seated_rock_ledges=len(ledges),exposed_water_segments=len(river.data.polygons),lid_ownership=True)
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
