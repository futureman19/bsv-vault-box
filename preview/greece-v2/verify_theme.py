from pathlib import Path
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;n=R.name.split('-')[0];bpy.ops.wm.open_mainfile(filepath=str(R/(n+'.blend')),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update()
def family(prefix,count):
 objs=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(objs)==count and all(o.parent==lid for o in objs),(prefix,len(objs));return objs
def ray(x,y,z,direction,expected):
 hit,loc,_,_,o,_=bpy.context.scene.ray_cast(dep,Vector((x,y,z)),Vector(direction));assert hit and o.name.startswith(expected),(x,y,z,o.name if o else None,expected);return [o.name,*loc]
def bvh(o):
 ev=o.evaluated_get(dep);m=ev.to_mesh();t=BVHTree.FromPolygons([o.matrix_world@v.co for v in m.vertices],[list(p.vertices) for p in m.polygons]);ev.to_mesh_clear();return t
def height(o):return max(v.co.z for v in o.data.vertices)-min(v.co.z for v in o.data.vertices)
def fracture(o):
 zs=[v.co.z for v in o.data.vertices];base=min(zs);top=[z-base for z in zs if z>max(zs)-.02];return sum(top)/len(top),min(top),max(top)
probes=[];ruin={}
if n=='greece':
 shafts=family('Temple / fluted',46);family('Olive / foliage',9);family('Olive / bough',9);family('Temple / architrave',2);family('Temple / stylobate',3);family('Hill / weathered',1)
 # Roofless ruin: the pitched roof, both pediments and the cornice are gone from the source.
 gone=[o.name for o in bpy.data.objects if o.name.startswith(('Temple / pitched','Temple / ivory pediment','Temple / ochre cornice'))];assert not gone,gone
 # Six shafts snapped at six different heights: the fractured top ring (jagged teeth included) lies within 30-60% of the
 # 0.474 profile and is irregular rather than saw-cut flat; the other forty shafts stand full height.
 broken=sorted((round(height(o),4),o.name) for o in shafts if height(o)<.474*.75);lo,hi=.474*.30,.474*.60
 assert len(broken)==6 and len({h for h,_ in broken})==6,broken
 for _,name in broken:
  nominal,low,high=fracture(bpy.data.objects[name]);assert lo-1e-5<=nominal<=hi+1e-5 and lo-1e-5<=low and high<=hi+1e-5 and .005<=high-low<=.02,(name,nominal,low,high)
 assert all(abs(height(o)-.474)<1e-5 for o in shafts if o.name not in {name for _,name in broken})
 ruin['snapped_shafts']=broken;ruin['roofless']=True
 # Down the centre to the open stylobate (no roof), and onto each end architrave; between front shafts there is no long-side architrave.
 probes+=[ray(.25,.12,4,(0,0,-1),'Temple / stylobate'),ray(.24-8*.109,.12,4,(0,0,-1),'Temple / architrave'),ray(.24+8*.109,.12,4,(0,0,-1),'Temple / architrave'),ray(.2945,-.258,4,(0,0,-1),'Temple / stylobate')]
 # Snapped shafts are hit from above at their fractured tops, well below the 2.761 capital height of standing shafts.
 for h,name in broken:
  o=bpy.data.objects[name];cx=sum(v.co.x for v in o.data.vertices)/len(o.data.vertices);cy=sum(v.co.y for v in o.data.vertices)/len(o.data.vertices)
  hit=ray(cx,cy,4,(0,0,-1),'Temple / fluted');assert hit[3]<2.287+.474*.60+.02,(name,'still capital height',hit);probes.append(hit)
 probes+=[ray(-1.35,.22,3,(0,0,-1),'Hill'),ray(-1.21,-.23,4,(0,0,-1),'Olive')];z=2.5
 # Through one shaft and through the clear aisle between adjacent shafts.
 probes.append(ray(.24,-1.6,z,(0,1,0),'Temple / fluted'));assert not bpy.context.scene.ray_cast(dep,Vector((.2945,-1.6,z)),Vector((0,1,0)))[0]
 # Olive canopy, boughs and bole must not intersect any temple geometry (colonnade, stylobate or architrave).
 olive={o.name:bvh(o) for o in bpy.data.objects if o.name.startswith('Olive')};temple={o.name:bvh(o) for o in bpy.data.objects if o.name.startswith('Temple')}
 overlaps=[[a,b] for a,t in olive.items() for b,u in temple.items() if t.overlap(u)];assert not overlaps,overlaps
 ruin['olive_temple_overlaps']=overlaps
else:
 family('Taj / corner minaret',4);family('Taj / roof pavilion',4);family('Taj / great onion dome',1);family('Lotus / carved petal',54);family('Taj / pointed portal',12)
 for xx in [-1.12,1.12]:
  for yy in [-.41,.67]:probes.append(ray(xx,yy,4,(0,0,-1),'Taj / gilded finial'))
 probes.extend([ray(0,.18,4,(0,0,-1),'Taj / gilded finial'),ray(0,-.74,3,(0,0,-1),'Lotus / marigold heart'),ray(.8,-.15,3,(0,0,-1),'Taj / marble plinth')])
(R/'theme-check.json').write_text(json.dumps({'asset':n,'evaluated_rays':probes,'feature_counts_and_lid_ownership':True,'roofless_ruin':ruin},indent=2));print(probes)