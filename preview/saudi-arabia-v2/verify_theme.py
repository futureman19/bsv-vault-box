from pathlib import Path
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;n=R.name.removesuffix('-v2');bpy.ops.wm.open_mainfile(filepath=str(R/(n+'.blend')),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update()
def family(prefix,count):
 objs=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(objs)==count and all(o.parent==lid for o in objs),(prefix,len(objs));return objs
def ray(x,y,z,direction,expected):
 hit,loc,_,_,o,_=bpy.context.scene.ray_cast(dep,Vector((x,y,z)),Vector(direction));assert hit and o.name.startswith(expected),(x,y,z,o.name if o else None,expected);return [o.name,*loc]
def bvh(o):
 ev=o.evaluated_get(dep);m=ev.to_mesh();t=BVHTree.FromPolygons([o.matrix_world@v.co for v in m.vertices],[list(p.vertices) for p in m.polygons]);ev.to_mesh_clear();return t
probes=[]

import math
river=family('Oil / winding',1)[0];banks=family('Dune / windward',2);family('Pump / crescent',1);family('Pump / pitman',2);family('Pump / crank',2);family('Pump / Samson',4)
for j in range(72):
 x=-1.72+(j+.5)*3.44/72;probes.append(ray(x,-.20+.27*math.sin(2.7*x+.55)+.07*math.sin(5*x),4,(0,0,-1),'Oil / winding'))
assert river.active_material.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value<.15
assert all(max(v.co.z for v in o.data.vertices)>2.16 for o in banks)
probes.append(ray(.42-.58,.49,4,(0,0,-1),'Pump / crescent'))

(R/'theme-check.json').write_text(json.dumps(dict(asset=n,feature_counts_and_lid_ownership=True,evaluated_rays=probes),indent=2));print('THEME PASS',len(probes))
