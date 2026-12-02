import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent;bpy.ops.wm.open_mainfile(filepath=str(R/'costa-rica.blend'),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get()
def group(s):return [o for o in O if o.name.startswith(s)]
def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
groups={'Canopy heart bough':1,'Sloth hooked limb':4,'Sloth curved claw':12,'Sloth eye mask':2,'Canopy lance leaf':56,'Volcano fluted cone':1,'Volcano smoke':4}
counts={s:len(group(s)) for s in groups};assert counts==groups
from mathutils.bvhtree import BVHTree
def tree(o):return BVHTree.FromPolygons(verts(o),[tuple(f.vertices) for f in o.data.polygons])
bough=tree(O['Canopy heart bough']);assert all(bough.overlap(tree(o)) for o in group('Sloth hooked limb'));assert tree(O['Lid / polished slab']).overlap(bough)
belly=verts(O['Sloth belly']);assert min(v.z for v in belly)>2.48
# Volcano ring layout mirrors diorama.py: N segments per ring; rings 0..8 run base to rim, 9 is the inner crater lip, 10 the crater floor edge.
cone=O['Volcano fluted cone'];cv=verts(cone);N=28;assert len(cv)==11*N
rim=cv[8*N:9*N];lip=cv[9*N:10*N];floor=cv[10*N:11*N];rim_z=max(v.z for v in rim);floor_z=max(v.z for v in floor)
assert min(v.z for v in rim)>floor_z+.1,'crater floor must sit well below the rim'
assert all(lip[i].z<rim[i].z for i in range(N)),'crater wall must descend inward from the rim'
# Unmistakable backdrop: summit at ~3.55 above the canopy bough, centred back-right near (.62,.62), inside the 3.72 x 2.38 lid slab.
bough_top=max(v.z for v in verts(O['Canopy heart bough']));assert abs(rim_z-3.55)<.02 and rim_z>bough_top+.2
base=cv[:N];c=sum(base,Vector())/N;assert abs(c.x-.62)<.05 and abs(c.y-.62)<.05
assert all(-1.86<v.x<1.86 and -1.19<v.y<1.19 for v in cv)
# Volcanic colouring: dark basalt summit (slot 2), lighter ash band (slot 3), green only on the three lower belts (slots 0,1,5), dark crater (slot 4).
slots=cone.data.materials;col=lambda i:slots[i].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
rock=col(2);ash=col(3);assert max(rock[:3])<.12 and max(ash[:3])>.2 and ash[0]>rock[0]*2
band=lambda k:[f.material_index for f in cone.data.polygons if f.index//N==k]
assert band(7)==[2]*N and band(6)==[2]*N and band(5)==[3]*N and band(4)==[2]*N and band(3)==[2]*N
assert band(0)==[0]*N and band(1)==[1]*N and band(2)==[5]*N and band(8)==[4]*N and band(9)==[4]*N
# Smoke: four lid-owned light-grey puffs of decreasing size stacked upward, the largest emerging from the crater, drifting left over the lid.
smoke=group('Volcano smoke');puffs=sorted(smoke,key=lambda o:-o.dimensions.x);r=[o.dimensions.x for o in puffs];z=[o.matrix_world.translation.z for o in puffs]
assert all(r[i]>r[i+1] for i in range(3)) and all(z[i]<z[i+1] for i in range(3))
assert floor_z<z[0]-puffs[0].dimensions.z/2<rim_z and all(abs(o.matrix_world.translation.x-.62)<.5 and o.matrix_world.translation.y<1.19 for o in puffs)
sm=smoke[0].data.materials[0].node_tree.nodes['Principled BSDF'];assert min(sm.inputs['Base Color'].default_value[:3])>.5 and sm.inputs['Roughness'].default_value>=.9
assert all(o.parent==lid for o in O if o.name.startswith(('Sloth','Canopy','Forest','Volcano')))
report=dict(groups=counts,feature_geometry='PASS',lid_parentage='PASS',volcano=dict(rim_z=rim_z,bough_top_z=bough_top,crater_floor_z=floor_z,centre_xy=[c.x,c.y],smoke_puffs=len(smoke),smoke_top_z=max(o.matrix_world.translation.z+o.dimensions.z/2 for o in puffs)))
(R/'theme-check.json').write_text(json.dumps(report,indent=2));print('THEME PASS',json.dumps(report['volcano']))
