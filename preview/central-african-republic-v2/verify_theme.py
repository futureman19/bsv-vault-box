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

legs=family('Elephant / weight bearing',4);family('Elephant / curled trunk',1);family('Elephant / curved tusk',2);family('Elephant / fan ear',2)
if n=='thailand':
 ground=family('Temple / court',1)[0];towers=family('Prang / tiered porcelain',5);family('Temple / pitched roof',3);family('Orchid / petal',20);family('Prang / crown finial',5);family('Temple / chofa',6)
 probes=[ray(.66+a*.50,.36+b*.32,4,(0,0,-1),'Prang / crown finial') for a,b in [(0,0),(-1,-1),(-1,1),(1,-1),(1,1)]]
 probes += [ray(-.42,-.61,4,(0,0,-1),'Elephant'),ray(-.79,.24,4,(0,0,-1),'Temple / pitched roof')]
else:
 ground=family('Savanna / clearing',1)[0];family('Baobab / leaf crown',18);family('Baobab / rising bough',9);family('Sunset / enamel',1);family('Savanna / grass blade',39)
 probes=[ray(-.30,-.28,4,(0,0,-1),'Elephant'),ray(-1.19,.52,4,(0,0,-1),'Sunset'),ray(.73,.30,4,(0,0,-1),'Baobab')]
contacts=[o.name for o in legs if bvh(o).overlap(bvh(ground))];assert len(contacts)==4,contacts
(R/'theme-check.json').write_text(json.dumps({'reopened':n,'all_four_feet_intersect_terrain':contacts,'evaluated_rays':probes,'lid_ancestry':True},indent=2));print(probes,contacts)
