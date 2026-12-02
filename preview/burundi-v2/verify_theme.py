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
counts={k:summary(k) for k in ['Drum /','Hills /','Lake /']};assert counts['Hills /']==3 and len(named('Drum / hide tension peg'))==16
hits=[ray(-.64,.13),ray(.04,-.63),ray(.92,.06),ray(.36,.46)];assert hits[0][0].startswith('Drum / fitted hide') and hits[1][0].startswith('Lake /') and all(a.startswith('Hills /') for a,b in hits[2:]);assert hits[0][1]>3.0
res={'lid_owned':counts,'top_hits':hits,'tension_pegs':16,'gold_material':bpy.data.materials['Antique gold'].name};(R/'theme-check.json').write_text(json.dumps(res,indent=2));print(res)
