# Executed after mechanism setup in author.py. All miniature geometry belongs to the lid.
# Materials: sandstone, maroon, pearl, teal, gold, dark, oryx_fur, horn, hull, sail, glass, steel
# Helpers from author.py: mat, cube, tube, parent, lid, bpy, math, random, Vector

def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

# --- Body: sandstone shell + mother-of-pearl inlay bands + deep maroon stripe ---
for sy in [-1,1]:
 cube('Body / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),sandstone,bevel=.018)
 cube('Stripe / maroon',(0,sy*1.26,.95),(3.71,.02,.36),maroon,bevel=.003)
 cube('Inlay / pearl upper',(0,sy*1.265,1.32),(3.71,.02,.09),pearl,bevel=.003)
 cube('Inlay / pearl lower',(0,sy*1.265,.55),(3.71,.02,.09),pearl,bevel=.003)
for sx in [-1,1]:
 cube('Body / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),sandstone,bevel=.012,axis='Y')
 cube('Stripe / maroon end',(sx*1.87,0,.95),(.02,2.48,.36),maroon,bevel=.003)
 cube('Inlay / pearl upper end',(sx*1.87,0,1.32),(.02,2.48,.09),pearl,bevel=.003)
 cube('Inlay / pearl lower end',(sx*1.87,0,.55),(.02,2.48,.09),pearl,bevel=.003)
for sx in [-1,1]:
 for sy in [-1,1]:
  egg('Foot / brass button',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)

# --- Lid miniature: Doha corniche ---
# Water strip along the front edge; low sand dune lifts the skyline.
cube('Water / corniche',(0,-.80,2.03),(3.4,.45,.06),teal,bevel=.004,p=lid)
egg('Ground / dune',(0,.10,2.02),(1.5,.60,.06),sandstone)

# Dhow at rest on the water (front).
egg('Dhow / hull',(0,-.82,2.12),(.34,.13,.08),hull)
tube('Dhow / mast',[(0,-.82,2.16),(0,-.82,2.44)],[.012,.008],hull,sides=6,p=lid)
cube('Dhow / sail',(.05,-.82,2.30),(.02,.18,.34),sail,bevel=.004,p=lid)

# Oryx on the sand (front-right).
def oryx(x,y,z):
 egg('Oryx / body',(x,y,z+.14),(.22,.10,.16),oryx_fur)
 for sx in [-.08,.08]:
  for sy in [-.06,.06]:
   tube('Oryx / leg',[(x+sx,y+sy,z+.13),(x+sx,y+sy,z+.03)],[.024,.024],oryx_fur,sides=6,p=lid)
 egg('Oryx / head',(x+.02,y,z+.26),(.08,.06,.09),oryx_fur)
 for s in [-1,1]:
  tube('Oryx / horn',[(x+s*.02,y,z+.30),(x+s*.07,y,z+.46)],[.011,.003],horn,sides=5,p=lid)
oryx(.95,-.30,2.02)

# Skyline: seven distinct towers rising from the dune (rear half).
# 1. Twisted lattice tower (stacked, progressively rotated steel slabs).
for i in range(6):
 o=cube('Tower / twisted',(-.55,.55,2.07+i*.095),(.20,.20,.095),steel,bevel=.004,p=lid)
 o.rotation_euler.z=i*.35
# 2. Torch tower (slender pearl column + gold flame).
cube('Tower / torch column',(0,.60,2.22),(.24,.24,.34),pearl,bevel=.008,p=lid)
egg('Tower / torch flame',(0,.60,2.42),(.14,.14,.18),gold)
# 3. Overhang tower (glass core + bold cantilevered steel deck).
cube('Tower / overhang core',(.60,.50,2.16),(.22,.22,.28),glass,bevel=.006,p=lid)
cube('Tower / overhang deck',(.86,.50,2.28),(.52,.22,.10),steel,bevel=.006,p=lid)
# 4. Spire (slim glass tower).
cube('Tower / spire',(-.28,.18,2.20),(.17,.17,.40),glass,bevel=.02,p=lid)
# 5. Dome tower (sandstone base + pearl dome).
cube('Tower / dome base',(.32,.20,2.08),(.26,.26,.14),sandstone,bevel=.006,p=lid)
egg('Tower / dome cap',(.32,.20,2.20),(.14,.14,.10),pearl)
# 6. Slab tower (wide horizontal glass bar).
cube('Tower / slab',(0,-.10,2.16),(.58,.20,.16),glass,bevel=.01,p=lid)
# 7. Stepped tower (three receding tiers).
for i in range(3):
 s=.30-.08*i
 cube('Tower / stepped',(.95,.15,2.04+i*.10),(s,s,.10),steel,bevel=.004,p=lid)
