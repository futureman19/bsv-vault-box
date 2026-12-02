import bpy,json
from mathutils import Vector
from pathlib import Path
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'czechia.blend'),use_scripts=False);bpy.context.view_layer.update();sc=bpy.context.scene;dep=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];parts=[o for o in bpy.data.objects if o.name.startswith('Architecture /')];assert parts and all(o.parent==lid for o in parts)
def count(prefix):return sum(o.name.startswith(prefix) for o in bpy.data.objects)
def ray(x,z):
 hit,loc,no,idx,obj,m=sc.ray_cast(dep,Vector((x,-1.05,z)),Vector((0,1,0)),distance=2.1);return obj.name if hit else None
counts={n:count('Architecture / '+n) for n in ['spire','bridge tower arch pier','crystal step cut','engraved lancet']};assert list(counts.values())==[3,2,16,12],counts
probes=[ray(x,2.21) for x in [.84,.93,1.02,.69,1.17]];assert probes[:3]==[None]*3 and all('arch pier' in v for v in probes[3:]),probes
# Shared helpers for the lid composition and body crystal families.
def objs(prefix):return [o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(prefix)]
def box(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return ([min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)])
def overlap(a,b):return all(a[0][i]<b[1][i] and b[0][i]<a[1][i] for i in range(3))
def bsdf(o):
 m=o.data.materials[0];p=m.node_tree.nodes.get('Principled BSDF');return dict(name=m.name,base=[round(v,3) for v in p.inputs['Base Color'].default_value[:3]],roughness=round(p.inputs['Roughness'].default_value,3),metallic=round(p.inputs['Metallic'].default_value,3))
def near(c,target,tol=1e-3):return len(c)==len(target) and max(abs(a-b) for a,b in zip(c,target))<tol
# Lid: pale bevelled Old Town paving under the cathedral, slightly smaller than the enamel field and ~.06 tall; the 16 garnets keep their stations clear of it.
plinth=objs('Architecture / Old Town paving');river=objs('Architecture / Vltava inlay');deck=objs('Architecture / bridge approach paving');assert len(plinth)==1 and len(river)==1 and len(deck)==3,(len(plinth),len(river),len(deck))
pb=box(plinth[0]);rb=box(river[0]);eb=box(bpy.data.objects['Architecture / enamel field'])
assert abs(pb[1][2]-pb[0][2]-.06)<1e-4 and abs(pb[0][2]-eb[1][2])<1e-4,pb
assert 3.2<pb[1][0]-pb[0][0]<eb[1][0]-eb[0][0] and 1.4<pb[1][1]-pb[0][1]<eb[1][1]-eb[0][1] and pb[0][0]>eb[0][0] and pb[1][0]<eb[1][0] and pb[0][1]>eb[0][1] and pb[1][1]<eb[1][1],('plinth footprint within enamel field',pb,eb)
stone=bsdf(plinth[0]);assert stone['base'][0]>.5 and stone['metallic']==0 and stone['roughness']>.4,stone
bezels=objs('Architecture / crystal bezel');cuts=objs('Architecture / crystal step cut');assert len(bezels)==16 and len(cuts)==16
stations=sorted(tuple(round((box(o)[0][i]+box(o)[1][i])/2,3) for i in (0,1)) for o in bezels);assert stations==sorted((x,y) for x in [-1.48,-1.08,-.66,-.25,.25,.66,1.08,1.48] for y in [-.895,.895]),stations
assert all(box(o)[0][2]<2.03 for o in bezels+cuts) and not any(overlap(pb,box(o)) for o in bezels+cuts),'garnets unmoved and clear of the plinth'
for n in ['Architecture / nave','Architecture / square belfry','Architecture / bridge tower arch pier']:
 bs=[box(o) for o in objs(n)];assert bs and all(pb[0][2]-.012<b[0][2]<pb[1][2] for b in bs),('standing on the plinth',n,bs)
# Vltava inlay: dark teal glossy water, ~.30 wide, running along y beneath the bridge tower, flush with the paving top.
water=bsdf(river[0]);assert near(water['base'],[.02,.12,.16]) and water['roughness']==.10 and water['metallic']==0,water
assert abs((rb[1][0]-rb[0][0])-.30)<1e-3 and rb[1][1]-rb[0][1]>1.5 and rb[1][1]-rb[0][1]>4*(rb[1][0]-rb[0][0]),rb
tower=box(bpy.data.objects['Architecture / bridge tower gallery']);tc=[(tower[0][i]+tower[1][i])/2 for i in range(3)]
assert tower[0][0]<rb[0][0] and rb[1][0]<tower[1][0] and rb[0][1]<tc[1]<rb[1][1] and rb[0][2]>pb[0][2] and pb[1][2]<=rb[1][2]<pb[1][2]+.01,('river under the bridge tower',rb,tower)
# Approach paving is a deck: every plank spans the water bank to bank above its surface; open water stays in front and behind.
for o in deck:
 b=box(o);assert b[0][0]<rb[0][0] and b[1][0]>rb[1][0] and rb[1][2]-.01<b[0][2]<=rb[1][2] and b[1][2]>rb[1][2]+.02,(o.name,b)
front=[box(o) for o in deck if box(o)[1][1]<tc[1]];assert len(front)==len(deck) and min(b[0][1] for b in front)>rb[0][1]+.1 and max(b[1][1] for b in front)<tc[1],'open water before the deck'
# Body: five brass bezel panels per long wall, each holding a 3x2 grid of Bohemian crystal cuts proud of the walnut.
cb=objs('Case / Bohemian bezel');cf=objs('Case / Bohemian facet');assert len(cb)==10 and len(cf)==60,(len(cb),len(cf))
bb=[box(o) for o in cb];assert sum(b[1][1]<0 for b in bb)==5 and sum(b[0][1]>0 for b in bb)==5,'five panels per wall'
assert all(bsdf(o)['name']=='Brass / satin' for o in cb) and all(near(bsdf(o)['base'],[.82,.88,.95]) and bsdf(o)['roughness']==.06 and bsdf(o)['metallic']==.10 for o in cf),'Bohemian crystal material'
per=[0]*10
for o in cf:
 fb=box(o);owners=[i for i,b in enumerate(bb) if b[0][0]-.005<fb[0][0] and fb[1][0]<b[1][0]+.005 and b[0][2]-.005<fb[0][2] and fb[1][2]<b[1][2]+.005 and (b[1][1]<0)==(fb[1][1]<0)]
 assert len(owners)==1,(o.name,fb);per[owners[0]]+=1
 assert (fb[0][1]<-1.27 and fb[1][1]<-1.24) if fb[1][1]<0 else (fb[1][1]>1.27 and fb[0][1]>1.24),('proud of the walnut face',o.name,fb)
assert per==[6]*10,per
grids={}
for i,b in enumerate(bb):
 own=[o for o in cf if (b[1][1]<0)==(box(o)[1][1]<0) and b[0][0]-.005<box(o)[0][0] and box(o)[1][0]<b[1][0]+.005 and b[0][2]-.005<box(o)[0][2] and box(o)[1][2]<b[1][2]+.005];xs=sorted(set(round((box(o)[0][0]+box(o)[1][0])/2,3) for o in own));zs=sorted(set(round((box(o)[0][2]+box(o)[1][2])/2,3) for o in own));grids[i]=[len(xs),len(zs)]
assert all(g==[3,2] for g in grids.values()),grids
# Panels and stones clear the stringing, seams, latch seat, keeper, medallion, hinge mounts, side ring, feet and end walls; they sit below the lid seam.
keep=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(('Mount /','Medallion /','Latch /','Clasp /','Hinge /','Case / stringing','Dark seam','Side ring','Foot /','Case / end wall'))]
hits=[(o.name,k.name) for o in cb+cf for k in keep if overlap(box(o),box(k))];assert not hits,hits
assert all(b[1][2]<1.56 and b[0][2]>.41 for b in bb),'panels within the clear wall band'
report=dict(architecture_lid_meshes=len(parts),counts=counts,passage_and_solid_control=probes,lid_composition=dict(old_town_paving=stone,vltava_inlay=water,bridge_approach_paving=3,plinth_box=pb,river_box=rb,deck_boxes=[box(o) for o in deck]),body_crystal=dict(bohemian_bezel_panels=10,panels_per_wall=[5,5],bohemian_crystal_cuts=60,facets_per_panel=per,grid=grids,crystal=bsdf(cf[0])))
(R/'theme-check.json').write_text(json.dumps(report,indent=2));print(report)
