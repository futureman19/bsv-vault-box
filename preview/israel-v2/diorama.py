def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o
for sy in (-1,1):cube('Case / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.018)
for sx in (-1,1):
 cube('Case / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y')
 for sy in (-1,1):egg('Foot / brass button',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)
azure=mat('Ultramarine enamel',(.016,.055,.18),.25,.22);olive=mat('Olive / silver green',(.18,.265,.085),.55);twig=mat('Olive / bark',(.17,.105,.042));fruit=mat('Olive / ripe drupe',(.058,.043,.062),.32)
for sy in [-1,1]:cube('Enamel / long inset',(0,sy*1.242,.38),(3.70,.012,.05),azure,bevel=.002)
for sx in [-1,1]:cube('Enamel / end inset',(sx*1.863,0,.38),(.012,2.47,.05),azure,bevel=.002)
blocks=[mat('Hewn limestone '+str(i),c,.79) for i,c in enumerate([(.62,.49,.32),(.73,.62,.44),(.57,.43,.29),(.69,.54,.38)])]
for k in range(3):
 edges=[-1.64]+[a+.06*math.sin(4*j+k) for j,a in enumerate(([-1.12,-.56,.03,.61,1.19] if k%2==0 else [-1.41,-.86,-.28,.28,.86,1.40]))]+[1.64];
 for j,(a,b) in enumerate(zip(edges,edges[1:])):
  if k==2 and j in [0,len(edges)-2]:continue
  cube('Ashlar / course %d block %d'%(k,j),((a+b)/2,.49+.02*math.sin(j),2.081+.213*k),(b-a-.011,.40,.215),blocks[(j+2*k)%4],lid,.024)
# Independent brass triangle rails lie over a round blue enamel setting.
cx,cy=.78,-.46
egg('Star / enamel cabochon',(cx,cy,1.978),(.57,.53,.061),azure)
for direction in [-1,1]:
 pts=[(cx+.48*math.cos(math.pi/2*direction+j*math.tau/3),cy+.48*math.sin(math.pi/2*direction+j*math.tau/3),2.033+(direction+1)*.004) for j in range(3)]
 for j in range(3):tube('Star / brass triangle rail',[pts[j],pts[(j+1)%3]],[.031,.031],gold)
for j in range(8):
 x=-1.52+j*.185;y=-.74+j*.065;z=2.001+.015*math.sin(j*.45);tube('Olive / branch',[(x,y,z),(x+.188,y+.066,2.001+.015*math.sin((j+1)*.45))],[.029-j*.002,.027-j*.002],twig)
 for sign in [-1,1]:
  dx=.13;dy=sign*(.19+.04*math.cos(j));A=Vector((x+.07,y+.021,z));B=A+Vector((dx,dy,.07));C=A.lerp(B,.48);v=Vector((-dy,dx,0)).normalized()*.067;mesh('Olive / folded lance leaf',[A,B,C+v,C-v,C+Vector((0,0,.039))],[(0,2,4),(4,2,1),(1,3,4),(4,3,0)],olive)
 if j%2==0:egg('Olive / ripe fruit',(x+.04,y+.076,z+.032),(.062,.046,.054),fruit)
