def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

cream=mat('Ivory glaze',(.85,.73,.53),.33);blue=mat('Cobalt enamel',(.015,.068,.23),.27);pink=mat('Carmine glaze',(.80,.037,.14),.29);orange=mat('Tangerine',(.92,.225,.013),.41);ochre=mat('Saffron',(.97,.50,.027),.46);green=mat('Emerald',(.015,.24,.13),.33)
for sy in [-1,1]:cube('Body / long wall',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.018)
for sx in [-1,1]:
 cube('Body / end wall',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y')
 for sy in [-1,1]:egg('Foot / brass button',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)
def profile(n,x,y,rings,m,sides=24,p=lid):
 vs=[];fs=[]
 for z,r in rings:
  vs.extend([(x+r*math.cos(math.tau*i/sides),y+r*math.sin(math.tau*i/sides),z) for i in range(sides)])
 for j in range(len(rings)-1):
  for i in range(sides):a=j*sides+i;b=j*sides+(i+1)%sides;fs.append((a,b,b+sides,a+sides))
 fs.extend([tuple(reversed(range(sides))),tuple(range(len(vs)-sides,len(vs)))]);o=mesh(n,vs,fs,m,p)
 if m==end:
  layer=o.data.uv_layers.new(name='Glazed profile')
  for poly in o.data.polygons:
   for li in poly.loop_indices:
    co=o.data.vertices[o.data.loops[li].vertex_index].co
    if abs(poly.normal.z)>.7:u,v=co.x,co.y
    else:u,v=(co.y if abs(poly.normal.x)>.7 else co.x),co.z
    layer.data[li].uv=(u/.46,v/.46)
 return o
# Framed panel has a recessed ceramic field and a terracotta margin.
for sy in [-1,1]:
 for sx in [-1,1]:
  cube('Body / brass frame',(sx*.99,sy*1.242,.84),(1.26,.018,.90),gold,bevel=.009)
  cube('Body / zellige panel',(sx*.99,sy*1.254,.84),(1.20,.014,.84),end,bevel=.005)
for sx in [-1,1]:
 cube('Body / brass end frame',(sx*1.863,0,.84),(.018,1.71,.90),gold,bevel=.006,axis='Y');cube('Body / end zellige',(sx*1.875,0,.84),(.012,1.65,.84),end,bevel=.003,axis='Y')
sand=mat('Ochre limewash',(.56,.29,.096),.77);shade=mat('Umber under arch',(.16,.067,.023),.85);light=mat('Carved arch surrounds',(.72,.43,.18),.62);water=mat('Pool / turquoise glaze',(.015,.32,.35),.17,.28)
cube('Fountain / tiled court',(0,0,1.987),(3.32,1.99,.035),end,lid,.012)
x,y=.77,.27
for n,z,w,h,m in [('plinth',2.045,.75,.10,light),('main shaft',2.53,.55,.90,sand),('mosaic belt',2.945,.568,.11,end),('cornice',3.024,.62,.06,light),('parapet',3.081,.56,.073,sand),('lantern',3.24,.29,.26,sand),('upper cornice',3.38,.32,.035,light)]:cube('Minaret / '+n,(x,y,z),(w,w,h),m,lid,.006)
def arcface(n,offset,width,z,h,m,side):
 points=[(-width/2,0),(width/2,0),(width/2,h*.67),(.42*width,h*.80),(.26*width,h*.90),(0,h),(-.26*width,h*.90),(-.42*width,h*.80),(-width/2,h*.67)];vs=[(x+offset+a,y-side[0],z+b) if side[1]==0 else (x-side[0],y+offset+a,z+b) for a,b in points];mesh(n,vs,[tuple(range(len(vs)))],m)
for face in [0,1]:
 for offset in [-.126,.126]:
  arcface('Minaret / carved ogive',offset,.22,2.28,.53,light,(.278,face));arcface('Minaret / recessed lancet',offset,.153,2.29,.45,shade,(.280,face))
 for off in [-.065,.065]:arcface('Minaret / belfry opening',off,.082,3.15,.14,shade,(.148,face))
profile('Minaret / pavilion cap',x,y,[(3.39,.21),(3.46,.14),(3.49,.04)],green,4);tube('Minaret / finial rod',[(x,y,3.485),(x,y,3.735)],[.012,.008],gold)
for z,r in [(3.53,.052),(3.61,.038),(3.675,.025)]:egg('Minaret / finial orb',(x,y,z),(r,r,r),gold)
x,y=-.66,-.13
profile('Fountain / stepped octagonal pool',x,y,[(1.997,.66),(2.045,.73),(2.10,.7),(2.17,.7),(2.17,.59),(2.06,.53)],end,8);profile('Fountain / still water',x,y,[(2.075,.576),(2.105,.603)],water,8)
profile('Fountain / central pedestal',x,y,[(2.10,.15),(2.14,.17),(2.22,.078),(2.29,.095),(2.36,.29),(2.39,.31),(2.39,.26),(2.35,.20)],cream,20);profile('Fountain / jet',x,y,[(2.35,.035),(2.48,.031),(2.56,.017)],water,12);egg('Fountain / jet bead',(x,y,2.56),(.022,.022,.036),water)
for i in range(8):
 a=i*math.tau/8;b=(i+1)*math.tau/8;tube('Fountain / ochre coping',[(x+.65*math.cos(a),y+.65*math.sin(a),2.17),(x+.65*math.cos(b),y+.65*math.sin(b),2.17)],[.026,.026],ochre,sides=8)
# A faceted brass lantern projects from the front medallion rather than dangling.
profile('Lantern stud / brass cage',0,-1.336,[(.708,.024),(.745,.09),(.78,.083),(.916,.083),(.965,.095),(1.025,.024)],gold,6,None);profile('Lantern stud / amber glass',0,-1.339,[(.785,.087),(.904,.087)],ochre,6,None)
for i in range(6):
 a=i*math.tau/6;xx=.087*math.cos(a);yy=-1.339+.087*math.sin(a);tube('Lantern stud / rib',[(xx,yy,.779),(xx,yy,.917)],[.009,.009],gold,p=None,sides=6)
