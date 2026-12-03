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

cloth=mat('Navy pastoral copperplate on cream',(.7,.7,.6));maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long woven band',(0,sy*1.244,.78),(3.71,.012,1.10),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/1.10+.5
for sx in [-1,1]:
 o=cube('Sash / end woven band',(sx*1.863,0,.78),(.012,2.482,1.10),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/1.10+.5

iron=mat('Patinated tower iron',(.202,.115,.063),.42,.52);cream=mat('Limestone facade',(.8,.67,.46));zinc=mat('Zinc mansards',(.15,.21,.29),.44,.32);glass=mat('Dormer glazing',(.026,.061,.09));lav=mat('Lavender spikes',(.39,.18,.56));sage=mat('Silver sage foliage',(.15,.24,.13))
levels=[(1.974,.385),(2.17,.29),(2.36,.205),(2.57,.145),(2.76,.10),(3.03,.061),(3.29,.032)];cx=-.18;cy=.18
for sx in [-1,1]:
 for sy in [-1,1]:tube('Eiffel / sweeping pier',[(cx+sx*w,cy+sy*w,z) for z,w in levels],[.05,.037,.029,.026,.020,.016,.013],iron,sides=6)
for k in range(1,len(levels)-1):
 za,wa=levels[k];zb,wb=levels[k+1]
 for side in [-1,1]:
  for axis in [0,1]:
   for q in [-1,1]:
    a=[q*wa,side*wa];b=[-q*wb,side*wb];a=a[::1 if axis==0 else -1];b=b[::1 if axis==0 else -1];tube('Eiffel / diagonal lattice',[(cx+a[0],cy+a[1],za),(cx+b[0],cy+b[1],zb)],[.010,.008],iron,sides=5)
for side in [-1,1]:
 for axis in [0,1]:
  pts=[]
  for j in range(13):
   a=j*math.pi/12;x=.34*math.cos(a);z=2.05+.25*math.sin(a);y=side*(.355-(z-2.05)*.45);x,y=(x,y) if not axis else (y,x);pts.append((cx+x,cy+y,z))
  tube('Eiffel / arcade',pts,[.016]*13,iron,sides=6)
for k in [2,4,6]:
 z,w=levels[k];cube('Eiffel / gallery',(cx,cy,z),(2*w+.055,2*w+.055,.046),iron,lid,.004)
tube('Eiffel / antenna',[(cx,cy,3.29),(cx,cy,3.45)],[.021,.008],iron)
for x,y,w,h in [(-1.12,.32,.58,.31),(-1.25,-.31,.67,.26),(.78,.36,.51,.37),(1.37,.28,.54,.3),(.99,-.24,.83,.24)]:
 z=1.974+h;dep=.38;cube('Mansard / limestone block',(x,y,1.974+h/2),(w,dep,h),cream,lid,.006);cube('Mansard / cornice',(x,y,z),(w+.032,dep+.032,.023),cream,lid,.003)
 vs=[(x+sx*(w/2-trim),y+sy*(dep/2-trim),z+dz) for trim,dz in [(0,.012),(.071,.15)] for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]];mesh('Mansard / zinc hip',vs,[(0,3,2,1),(4,5,6,7)]+[(j,(j+1)%4,4+(j+1)%4,4+j) for j in range(4)],zinc)
 for q in [-1,0,1]:
  xx=x+q*w*.31;cube('Mansard / dormer',(xx,y-.154,z+.077),(.07,.095,.084),cream,lid,0);cube('Mansard / dormer pane',(xx,y-.204,z+.074),(.044,.007,.051),glass,lid,0);cube('Mansard / tall window',(xx,y-.193,z-.098),(.056,.009,.112),glass,lid,0)
 cube('Mansard / chimney',(x+.14,y+.044,z+.17),(.053,.061,.13),cream,lid,.003)
for i in range(19):
 x=-1.48+i*.162;y=-.69+.085*math.cos(3*x);egg('Lavender / mound',(x,y,2.002),(.104,.087,.055),sage)
 for j in range(3):
  dx=(j-1)*.043;egg('Lavender / bloom',(x+dx,y+.018*(j%2),2.075+.017*math.cos(7*x+j)),(.021,.02,.067),lav,rot=.22*(j-1))
