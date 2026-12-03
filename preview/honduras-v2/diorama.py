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
cloth=mat('Abstract marquetry',(.31,.19,.06),.38,.12);maptex(cloth,'band.png','Base Color')
for sy in [-1,1]:
 o=cube('Sash / long decorative band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end decorative band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

stone=mat('Rose tuff',(.38,.24,.14),.89);carve=mat('Cut ochre tuff',(.54,.36,.205),.83);deep=mat('Lichen-shadow relief',(.18,.146,.076),.89); jade=mat('Terrace moss',(.12,.205,.088),.85)
red=mat('Scarlet plumage',(.74,.025,.017),.38);blue=mat('Ultramarine flights',(.017,.104,.44),.38);yellow=mat('Saffron coverts',(.99,.53,.019),.41);iv=mat('Warm ivory',(.9,.76,.55));black=mat('Onyx bill tip',(.024,.017,.014));branch=mat('Weathered perch',(.18,.078,.036))
for idx,(x,y,h) in enumerate([(-.92,.20,.93),(-.20,.45,.68)]):
 for j,(w,z) in enumerate([(.78,2.02),(.63,2.09),(.50,2.15)]):cube('Stela / terrace',(x,y,z),(w,w*.83,.09),jade if j==0 else stone,lid,.024)
 cube('Stela / carved upright',(x,y,2.16+h/2),(.39,.27,h),stone,lid,.053)
 for j in range(3):
  z=2.27+j*(h-.23)/3;cube('Stela / relief register',(x,y-.137,z),(.33,.036,.058),carve,lid,.015)
  for k in [-1,1]:egg('Stela / scroll boss',(x+.114*k,y-.148,z+.065),(.053,.033,.061),deep)
 egg('Stela / lozenge crest',(x,y-.13,2.16+h-.14),(.105,.052,.125),carve);cube('Stela / eroded cornice',(x,y,2.16+h-.022),(.43,.31,.08),carve,lid,.032)
ring('Macaw / perch root',.78,-.05,.55,.36,[(1,1.972),(.91,2.04),(.61,2.10)],jade,irreg=.06)
tube('Macaw / forked perch',[(.85,-.05,2.04),(.81,-.035,2.20),(.94,-.03,2.34),(1.24,.02,2.41)],[.13,.085,.082,.039],branch)
tube('Macaw / branch tip',[(.93,-.03,2.33),(.67,-.08,2.37),(.48,-.11,2.42)],[.079,.060,.026],branch)
for y in [-.12,.04]:
 tube('Macaw / ankle',[(.84,y,2.53),(.87,y,2.40),(.80,y-.028,2.37)],[.035,.032,.019],black)
 for j in range(2):tube('Macaw / gripping toe',[(.86+j*.05,y,2.40),(.85+j*.05,y-.05,2.38),(.86+j*.05,y-.064,2.34)],[.021,.017,.009],black)
for j in range(3):egg('Macaw / tapering tail', (1.19+.035*j,-.04+j*.058,2.46-.03*j),(.071,.044,.36-.035*j),red if j==1 else blue,rot=-.95)
egg('Macaw / breast',(.86,-.03,2.67),(.227,.185,.33),red,rot=-.46);egg('Macaw / crown',(.67,-.046,2.93),(.201,.172,.202),red)
for sign in [-1,1]:
 y=-.03+sign*.145;egg('Macaw / wing mantle',(.94,y,2.70),(.14,.058,.24),red,rot=-.68)
 for j in range(3):
  egg('Macaw / primary feather',(1.059+.044*j,y+sign*.023,2.55+.029*j),(.048,.027,.177),blue,rot=-.70);egg('Macaw / wing covert',(.98+.043*j,y+sign*.046,2.667+.022*j),(.045,.027,.101),yellow,rot=-.68)
 egg('Macaw / cheek patch',(.604,-.046+sign*.145,2.934),(.111,.037,.098),iv);egg('Macaw / eye',(.584,-.046+sign*.181,2.964),(.026,.012,.024),black)
 for j in range(3):tube('Macaw / cheek marking',[(.616+j*.016,-.046+sign*.178,2.919),(.637+j*.016,-.046+sign*.174,2.901)],[.0045,.003],red)
tube('Macaw / hooked upper bill',[(.552,-.052,2.94),(.474,-.053,2.937),(.427,-.051,2.897),(.427,-.051,2.832)],[.083,.072,.043,.010],iv);egg('Macaw / lower mandible',(.49,-.052,2.862),(.059,.067,.054),black)
