def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

for sy in [-1,1]:cube('Case / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.012)
for sx in [-1,1]:
 cube('Case / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y')
 for sy in [-1,1]:egg('Foot / turned gold',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)

def ring(n,cx,cy,rx,ry,levels,m,N=56,irreg=.03):
 vs=[];fs=[]
 for scale,z in levels:
  for j in range(N):
   t=math.tau*j/N;w=1+irreg*(math.sin(3*t+.4)+.55*math.cos(7*t));vs.append((cx+rx*w*scale*math.cos(t),cy+ry*w*scale*math.sin(t),z))
 for k in range(len(levels)-1):
  for j in range(N):a=k*N+j;b=k*N+(j+1)%N;fs.append((a,b,b+N,a+N))
 fs.extend([tuple(reversed(range(N))),tuple(range(len(vs)-N,len(vs)))]);return mesh(n,vs,fs,m)
def roof(n,x,y,z,w,d,h,m):
 v=[(x+a*w,y+b*d,z+c*h) for b in [-.5,.5] for a,c in [(-.5,0),(.5,0),(0,1)]];return mesh(n,v,[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],m)

accent=mat('Lid field',(.3,.3,.2));maptex(accent,'weave.png','Base Color');slab.data.materials[0]=accent
mud=mat('Sun cured banco',(.51,.257,.111));lit=mat('Ochre plaster',(.62,.343,.157));tim=mat('Toron wood',(.12,.066,.027));white=mat('Pale finial',(.81,.72,.54));shadow=mat('Deep portals',(.068,.035,.02));water=mat('Niger enamel',(.033,.26,.27),.19);sand=mat('Silt margin',(.65,.42,.18));
cube('Djenne / plinth',(-.12,.30,2.025),(2.68,1.12,.105),lit,lid,.04);cube('Djenne / prayer hall',(-.12,.34,2.253),(2.32,.83,.36),mud,lid,.045)
for x in [-.98,-.12,.74]:
 ring('Djenne / tower',x,-.035,.224,.232,[(1,2.072),(.87,2.53),(.68,2.72),(.37,2.84),(.23,2.91)],lit,12,0);egg('Djenne / finial',(x,-.035,2.931),(.034,.034,.056),white)
 for z,depth in [(2.32,.207),(2.49,.192),(2.64,.165)]:
  for dx in [-.092,0,.092]:tube('Djenne / toron',[(x+dx,-depth+.018,z),(x+dx,-depth-.098,z+.009)],[.014,.014],tim,sides=6)
for j in range(13):
 x=-1.23+j*.185;ring('Djenne / pilaster',x,-.065,.061,.076,[(1,2.075),(.77,2.43),(.54,2.49),(.22,2.533)],mud,8,0)
for x in [-.69,-.51,.24,.44]:cube('Djenne / doorway',(x,-.08,2.191),(.083,.015,.215),shadow,lid,.012)
for side in [-1,1]:
 for i in range(4):ring('Djenne / side buttress',-.12+side*1.15,.12+i*.176,.082,.06,[(1,2.073),(.6,2.44),(.32,2.50)],lit,8,0)
for name,w,z,m in [('Niger / alluvial margin',.201,1.987,sand),('Niger / river bend',.146,1.996,water)]:
 vs=[];fs=[]
 for i in range(41):
  t=i/40;x=-1.61+t*3.18;y=-.635+.17*math.sin(t*math.tau*1.12+.22);a=math.atan2(.17*math.tau*1.12*math.cos(t*math.tau*1.12+.22),3.18);ww=w*(.72+.28*math.sin(t*math.pi));
  for sign in [-1,1]:vs.append((x-sign*math.sin(a)*ww,y+sign*math.cos(a)*ww,z))
  if i:fs.append((2*i-2,2*i,2*i+1,2*i-1))
 o=mesh(name,vs,fs,m);mod=o.modifiers.new('Inlay depth','SOLIDIFY');mod.thickness=z-1.974;select(o);bpy.ops.object.modifier_apply(modifier=mod.name)
