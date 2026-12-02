from pathlib import Path
import bpy,json
from mathutils import Vector
R=Path(__file__).resolve().parent
slug=R.name.removesuffix('-v2');bpy.ops.wm.open_mainfile(filepath=str(R/(slug+'.blend')),use_scripts=False);dep=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge']
def named(prefix):return [o for o in bpy.data.objects if o.name.startswith(prefix)]
def ray(x,y):
 hit,p,n,_,o,_=bpy.context.scene.ray_cast(dep,Vector((x,y,5)),Vector((0,0,-1)));assert hit;return o.name,round(p.z,4)
def summary(prefix):
 a=named(prefix);assert a and all(o.parent==lid for o in a);return len(a)
counts={k:summary(k) for k in ['Volcano /','Canopy /']};assert counts['Canopy /']==110;faces=named('Band / tapered carved face');assert len(faces)==12 and all(not o.parent for o in faces);assert len(named('Band / eye bead'))==24 and len(named('Band / bead row'))==36
hits=[ray(.16,.20),ray(-.6,.25)];assert hits[0][0].startswith('Volcano /') and hits[0][1]>2.9 and hits[0][1]-hits[1][1]>.23;assert bpy.data.materials['Volcanic basalt']
res={'lid_owned':counts,'top_hits':hits,'carved_faces':12,'eye_beads':24,'accent_beads':36,'gold_material':bpy.data.materials['Antique gold'].name};(R/'theme-check.json').write_text(json.dumps(res,indent=2));print(res)
