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
banks=group('Highveld / folded');arch=group('Arch / invented')[0];river=group('River / serpentine')[0];assert len(banks)==2 and all(o.parent==lid for o in [arch,river,*banks]);contacts=[bool(tree(arch).overlap(tree(o))) for o in banks];assert all(contacts),contacts
crown=ray((.07,.12,4),(0,0,-1));assert crown[0]==arch.name and crown[1]>2.9
aperture=tree(arch).ray_cast(Vector((.07,-1.1,2.57)),Vector((0,1,0)))[0];assert aperture is None
# Independently evaluate each quad center: inlay must remain above the slab, including beneath span.
for f in river.data.polygons:
 c=river.matrix_world@f.center;hit=ray((c.x,c.y,2.12),(0,0,-1));assert hit[0]==river.name,(c,hit)
out=dict(bank_contacts=contacts,open_arch_ray=True,crown_height=crown[1],exposed_water_segments=len(river.data.polygons))
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
