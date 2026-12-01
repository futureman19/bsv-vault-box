from pathlib import Path
import bpy,json
from mathutils import Vector
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'north-korea.blend'),use_scripts=False);bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];bars=sorted((o for o in bpy.data.objects if o.name.startswith('Cell / iron bar')),key=lambda o:o.name);assert len(bars)==10 and all(o.parent==lid for o in bars)
def ray(x,y):
 hit,loc,n,i,o,m=bpy.context.scene.ray_cast(dep,Vector((x,y,3)),Vector((0,0,-1)));assert hit;return o.name,loc.z
floor=ray(0,.65);top=ray(0,0);assert floor[0]=='Cell / cold well floor' and top[0]=='Star / flush grille inlay';assert bpy.data.objects[top[0]].parent==lid
hits=[ray((i-4.5)*.298,.65) for i in range(10)];assert all(n==o.name and abs(z-top[1])<.00002 and z-floor[1]>.14 for (n,z),o in zip(hits,bars));front=bpy.data.objects['Star / front enamel'];assert front.parent is None and abs(front.location.x)<1e-8
assert len(front.data.vertices)==20 and len(bpy.data.objects[top[0]].data.vertices)==20
(R/'theme-check.json').write_text(json.dumps({'bar_rays':hits,'gap_ray':floor,'inlay_ray':top,'front_star_center':list(front.location),'lid_ownership':True},indent=2));print('THEME PASS')
