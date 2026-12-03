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
piers=group('Eiffel / sweeping');blocks=group('Mansard / limestone');blooms=group('Lavender / bloom');roof=group('Mansard / zinc');slab=bpy.data.objects['Lid / polished slab'];assert (len(piers),len(blocks),len(roof),len(blooms))==(4,5,5,57);assert all(o.parent==lid for pre in ['Mansard','Eiffel','Lavender'] for o in group(pre));assert all(tree(o).overlap(tree(slab)) for o in piers+blocks);assert all(o.data.polygons[1].normal.z>.99 for o in roof);spire=ray((-.18,.18,4),(0,0,-1));assert spire[0].startswith('Eiffel / antenna') and spire[1]>3.4;assert max((o.matrix_world@v.co).z for o in roof for v in o.data.vertices)<2.6;out=dict(tower_feet_seated=4,buildings_seated=5,dormers=len(group('Mansard / dormer pane')),roof_normals_up=True,lavender_spikes=len(blooms),spire_height=spire[1])
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
