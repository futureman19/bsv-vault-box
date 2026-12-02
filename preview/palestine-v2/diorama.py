# Executed after mechanism setup in author.py. All miniature geometry belongs to the lid.
# Materials: limestone, stone, soil, gold, black, white, green, red, bark, leafm, dark
# Helpers: mat, cube, egg, tube, mesh, parent, lid, bpy, math, random, Vector

tatblue = mat('Tatreez / indigo', (.10,.18,.42), .52)
tatcols = [red, green, tatblue]

def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

# --- Body: white base shell + flag bands + keffiyeh + tatreez relief ---
for sy in [-1,1]:
 cube('Body / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),white,bevel=.018)
 cube('Flag band / black',(0,sy*1.26,1.20),(3.71,.02,.28),black,bevel=.003)
 cube('Flag band / green',(0,sy*1.26,.58),(3.71,.02,.32),green,bevel=.003)
 cube('Flag band / red',(0,sy*1.26,.26),(3.71,.02,.32),red,bevel=.003)
 cube('Keffiyeh / band',(0,sy*1.25,1.45),(3.71,.015,.22),white,bevel=.003)
for sx in [-1,1]:
 cube('Body / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),white,bevel=.012,axis='Y')
 cube('Flag band / black end',(sx*1.87,0,1.20),(.02,2.48,.28),black,bevel=.003)
 cube('Flag band / green end',(sx*1.87,0,.58),(.02,2.48,.32),green,bevel=.003)
 cube('Flag band / red end',(sx*1.87,0,.26),(.02,2.48,.32),red,bevel=.003)
 cube('Keffiyeh / band end',(sx*1.87,0,1.45),(.02,2.48,.22),white,bevel=.003)
# Ball feet
for sx in [-1,1]:
 for sy in [-1,1]:
  egg('Foot / brass button',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)

# Keffiyeh stepped-check teeth (black diamonds) on the top band, all four faces.
def tooth(n,loc,m,axis='Y'):
 o=cube(n,loc,(.09,.02,.09),m,bevel=.002)
 if axis=='Y':o.rotation_euler.y=math.pi/4
 else:o.rotation_euler.x=math.pi/4
 return o
for sy in [-1,1]:
 for x in [-1.5,-1.1,-.7,-.3,.1,.5,.9,1.3]:
  tooth('Keffiyeh / tooth',(x,sy*1.272,1.45),black,'Y')
for sx in [-1,1]:
 for y in [-.9,-.45,0,.45,.9]:
  tooth('Keffiyeh / tooth',(sx*1.882,y,1.45),black,'X')

# Tatreez-style embroidery motifs (diamonds + squares) on the white band.
for sy in [-1,1]:
 for i,x in enumerate([-1.5,-1.1,-.7,-.3,.1,.5,.9,1.3]):
  c=tatcols[i%3]
  o=cube('Tatreez / motif',(x,sy*1.272,.90),(.10,.02,.10),c,bevel=.002)
  if i%2==0:o.rotation_euler.y=math.pi/4
for sx in [-1,1]:
 for i,y in enumerate([-.75,-.25,.25,.75]):
  c=tatcols[i%3]
  o=cube('Tatreez / motif',(sx*1.882,y,.90),(.10,.02,.10),c,bevel=.002)
  if i%2==0:o.rotation_euler.x=math.pi/4

# --- Lid miniature: terraced limestone hills, olive trees, stone house ---
egg('Ground / olive grove',(0,0.02,1.99),(1.70,1.02,.10),soil)
# Four terraces rising to the rear: soil slab + stone retaining wall each.
terr=[(-.72,2.04),(-.18,2.26),(.34,2.48),(.80,2.66)]
for i,(yf,zt) in enumerate(terr):
 yb=terr[i+1][0] if i+1<len(terr) else 1.06
 yc=(yf+yb)/2.0;depth=yb-yf
 cube('Terrace / soil %d'%i,(0,yc,zt-.05),(3.2,depth,.10),soil,bevel=.004,p=lid)
 zprev=2.00 if i==0 else terr[i-1][1]
 cube('Terrace / wall %d'%i,(0,yf,(zt+zprev)/2.0),(3.2,.09,zt-zprev+.02),stone,bevel=.003,p=lid)
# Low limestone ridge framing the rear.
cube('Hills / rear ridge',(0,1.00,2.65),(3.3,.26,.20),stone,bevel=.02,p=lid)

# Stone house with arched doorway, on the lowest terrace (front).
hx,hy,hz=-.12,-.42,2.04
cube('House / stone walls',(hx,hy,hz+.17),(.42,.34,.34),stone,bevel=.008,p=lid)
cube('House / flat roof',(hx,hy,hz+.35),(.48,.40,.06),stone,bevel=.004,p=lid)
cube('House / arched door',(hx,hy-.175,hz+.10),(.16,.02,.20),dark,bevel=.004,p=lid)
egg('House / arch head',(hx,hy-.175,hz+.20),(.16,.02,.09),dark)

# Olive trees: gnarled trunks + rounded silvery canopies.
def olive(L,x,y,zbase,h):
 tube('Olive / trunk %s'%L,[(x,y,zbase),(x+.05,y,zbase+h*.5),(x-.04,y,zbase+h*.78)],[.06,.045,.03],bark,sides=7,p=lid)
 egg('Olive / canopy %s0'%L,(x,y+.03,zbase+h*.8),(.30,.21,.17),leafm[0],rot=.3)
 egg('Olive / canopy %s1'%L,(x+.18,y,zbase+h*.9),(.22,.16,.14),leafm[1],rot=-.2)
 egg('Olive / canopy %s2'%L,(x-.16,y+.01,zbase+h*.9),(.20,.15,.13),leafm[2],rot=.5)
olive('A',-1.05,-.48,2.04,.9)
olive('B',.95,-.55,2.04,.82)
olive('C',-.75,.08,2.26,.72)
olive('D',.15,.30,2.26,.66)
olive('E',.55,.60,2.48,.52)
