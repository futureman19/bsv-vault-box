from pathlib import Path
import bpy,json
from mathutils import Vector
R=Path(__file__).resolve().parent;n=R.name.split('-')[0];bpy.ops.wm.open_mainfile(filepath=str(R/(n+'.blend')),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update()
def family(prefix,count):
 objs=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(objs)==count and all(o.parent==lid for o in objs),(prefix,len(objs));return objs
def ray(x,y,z,direction,expected):
 hit,loc,_,_,o,_=bpy.context.scene.ray_cast(dep,Vector((x,y,z)),Vector(direction));assert hit and o.name.startswith(expected),(x,y,z,o.name if o else None,expected);return [o.name,*loc]
probes=[]
if n=='greece':
 family('Temple / fluted',46);family('Olive / foliage',9);family('Temple / ivory pediment',2);family('Hill / weathered',1);probes+=[ray(.25,.12,4,(0,0,-1),'Temple / pitched'),ray(-1.35,.22,3,(0,0,-1),'Hill'),ray(-1.14,-.28,4,(0,0,-1),'Olive')];z=2.5
 # Through one shaft and through the clear aisle between adjacent shafts.
 probes.append(ray(.24,-1.6,z,(0,1,0),'Temple / fluted'));assert not bpy.context.scene.ray_cast(dep,Vector((.2945,-1.6,z)),Vector((0,1,0)))[0]
else:
 family('Taj / corner minaret',4);family('Taj / roof pavilion',4);family('Taj / great onion dome',1);family('Lotus / carved petal',54);family('Taj / pointed portal',12)
 for xx in [-1.12,1.12]:
  for yy in [-.41,.67]:probes.append(ray(xx,yy,4,(0,0,-1),'Taj / gilded finial'))
 probes.extend([ray(0,.18,4,(0,0,-1),'Taj / gilded finial'),ray(0,-.74,3,(0,0,-1),'Lotus / marigold heart'),ray(.8,-.15,3,(0,0,-1),'Taj / marble plinth')]);
(R/'theme-check.json').write_text(json.dumps({'asset':n,'evaluated_rays':probes,'feature_counts_and_lid_ownership':True},indent=2));print(probes)
