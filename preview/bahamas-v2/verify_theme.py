import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'bahamas.blend'),use_scripts=False)
shore=bpy.data.objects['Beach / curling sandbar'];lid=bpy.data.objects['Lid_Hinge'];assert shore.parent==lid
world=lambda o:[o.matrix_world@v.co for v in o.data.vertices]
results=[]
for o in bpy.data.objects:
 if not o.name.startswith('Coconut palm / leaning trunk'):continue
 verts=world(o);z=min(v.z for v in verts);root=[v for v in verts if v.z<z+.001];c=sum(root,Vector())/len(root);top=[v for v in verts if v.z>max(w.z for w in verts)-.001];q=sum(top,Vector())/len(top);lean=(q.xy-c.xy).length
 p=shore.matrix_world.inverted()@Vector((c.x,c.y,4));hit,loc,_,_=shore.ray_cast(p,Vector((0,0,-1)));assert hit
 depth=(shore.matrix_world@loc).z-c.z;assert .001<depth<.12 and lean>.15 and o.parent==lid;results.append(dict(trunk=o.name,root_embed=depth,lateral_lean=lean))
assert len(results)==2
f=bpy.data.objects['Cottage / stepped foundation'];vs=world(f);ctr=sum(vs,Vector())/len(vs);hit,p,*_=shore.ray_cast(shore.matrix_world.inverted()@Vector((ctr.x,ctr.y,4)),Vector((0,0,-1)));assert hit and min(v.z for v in vs)<(shore.matrix_world@p).z<max(v.z for v in vs)
(R/'theme-check.json').write_text(json.dumps(dict(palms=results,cottage_center_seated=True),indent=2))
