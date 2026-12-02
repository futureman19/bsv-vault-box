import bpy,json
from mathutils import Vector
from pathlib import Path
R=Path(__file__).resolve().parent;s=R.name[:-3];bpy.ops.wm.open_mainfile(filepath=str(R/(s+'.blend')),use_scripts=False);O=bpy.data.objects;L=O['Lid_Hinge'];D=bpy.context.evaluated_depsgraph_get();assert not any(o.type=='FONT' for o in O)
def hit(p,d):
 a=bpy.context.scene.ray_cast(D,Vector(p),Vector(d));return a[4].name if a[0] else None
def group(prefix,count,parent):
 g=[o for o in O if o.name.startswith(prefix)];assert len(g)==count and all(o.parent==parent for o in g),(prefix,len(g));return len(g)
r={'no_text_objects':True};r['hardware_material']=O['Latch / pin'].data.materials[0].name;assert r['hardware_material']=='Brass / satin'
if s=='brunei':
 r['forest_crowns']=group('Architecture / forest crown',33,L);r['minarets']=group('Architecture / minaret shaft',4,L);assert 'golden dome' in hit((.1,0,4),(0,0,-1));r['dome_visible_from_above']=True
else:
 r['stone_wedges']=group('Architecture / Stari Most voussoir',29,L);r['copper_bosses']=group('Panel / embossed rosette',6,None);assert hit((0,-.5,2.4),(0,1,0)) is None;assert hit((0,0,2.5),(0,0,-1))=='Inlay / Neretva channel';assert 'minaret' in hit((1.13,.42,4),(0,0,-1));r['clear_arch_and_river_below']=True
(R/'theme-check.json').write_text(json.dumps(r,indent=2));print(r)
