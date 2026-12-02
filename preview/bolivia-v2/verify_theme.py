import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'bolivia.blend'),use_scripts=False)
bpy.context.view_layer.update();objs=bpy.data.objects;lid=objs['Lid_Hinge'];counts={}
for pref,n in {'Cactus / ribbed column': 7, 'Cactus / upturned arm': 4, 'Mirror / column reflection': 7, 'Island / stratified outcrop': 1, 'Mirror / flooded sky': 1}.items():
 hits=[o for o in objs if o.name.startswith(pref)];counts[pref]=len(hits);assert len(hits)==n and all(o.parent==lid for o in hits)
slab=objs['Lid / polished slab'];assert slab.dimensions.x>1.5*slab.dimensions.y;assert objs['Gold / cap'].data.materials[0].name=='Antique gold'
island=objs['Island / stratified outcrop'];inv=island.matrix_world.inverted();gaps=[]
for o in [o for o in objs if o.name.startswith('Cactus / ribbed column')]:
 vs=[o.matrix_world@v.co for v in o.data.vertices];base=sorted(vs,key=lambda p:p.z)[:20];c=sum(base,Vector())/len(base);o2=inv@Vector((c.x,c.y,4));ok,p,*_=island.ray_cast(o2,inv.to_3x3()@Vector((0,0,-1)));assert ok;gap=c.z-(island.matrix_world@p).z;assert -.014<gap<-.010;gaps.append(gap)
counts['cactus_root_gaps']=gaps
(R/'theme-check.json').write_text(json.dumps(counts,indent=2));print(counts)
