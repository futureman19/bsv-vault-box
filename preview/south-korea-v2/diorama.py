def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

for sy in [-1,1]:
 cube('Case / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.012)
for sx in [-1,1]:
 cube('Case / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y')
 for sy in [-1,1]:egg('Foot / turned gold',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)

def rod(n,a,b,r,m):return tube(n,[a,b],[r,r],m,sides=8)
def light(n,c):
 m=mat(n,c,.22,.19);s=m.node_tree.nodes.get('Principled BSDF');s.inputs['Emission Color'].default_value=(*c,1);s.inputs['Emission Strength'].default_value=.48;return m
ink=mat('Obsidian lacquer',(.009,.012,.022),.21,.34);iv=mat('Ivory enamel',(.91,.87,.74),.3)
slab.data.materials[0]=ink
for o in bpy.data.objects:
 if o.name.startswith(('Interior','Case / clasp','Case / rim')):o.data.materials[0]=ink
pink=light('Hot pink neon',(1,.004,.27));cyan=light('Cyan neon',(.003,.79,1));amber=mat('Tiger amber',(.91,.32,.024),.31,.14)
cube('Stage / split level',(0,.02,2.04),(3.18,1.67,.15),ink,lid,.06)
for i in range(13):cube('Stage / footlight',((i-6)*.225,-.806,2.065),(.18,.033,.056),cyan if i%2 else pink,lid,.009)
for s,m in [(-1,pink),(1,cyan)]:
 x=s*1.03;y=.18
 rod('Lightstick / grip',(x,y,2.09),(x+s*.07,y,2.68),.074,ink);rod('Lightstick / luminous core',(x+s*.04,y-.066,2.27),(x+s*.066,y-.066,2.57),.016,m)
 x+=s*.07;pts=[(-.21,0),(-.31,.36),(-.12,.22),(0,.47),(.12,.22),(.31,.36),(.21,0),(-.21,0)]
 for a,b in zip(pts,pts[1:]):rod('Lightstick / crown filament',(x+a[0],y,2.65+a[1]),(x+b[0],y,2.65+b[1]),.033,m)
 cube('Stage / monitor cabinet',(s*1.24,-.42,2.31),(.33,.31,.43),ink,lid,.037)
 for z,r in [(2.24,.093),(2.42,.058)]:egg('Stage / monitor driver',(s*1.24,-.578,z),(r,.024,r),m)
egg('Tiger / head',(0,0,2.57),(.52,.32,.5),amber)
for s in [-1,1]:
 egg('Tiger / rounded ear',(s*.38,.01,2.94),(.16,.11,.17),ink);egg('Tiger / ear inset',(s*.38,-.085,2.95),(.099,.04,.104),amber)
 egg('Tiger / cheek ruff',(s*.34,-.12,2.50),(.23,.16,.22),iv);egg('Tiger / muzzle',(s*.117,-.302,2.46),(.17,.10,.114),iv)
 egg('Tiger / eye rim',(s*.19,-.27,2.73),(.103,.035,.065),ink,lid,s*.21);egg('Tiger / iris',(s*.19,-.30,2.73),(.045,.02,.042),cyan);egg('Tiger / pupil',(s*.19,-.32,2.73),(.015,.009,.033),ink)
 for j in range(3):
  z=2.49+j*.10;tube('Tiger / cheek stripe',[(s*.48,-.16,z+.07),(s*.39,-.245,z+.037),(s*(.29+.015*j),-.27,z+.018)],[.011,.025,.008],ink)
 for j in range(3):egg('Tiger / whisker spot',(s*(.08+.05*j),-.398+.012*j,2.46+.012*(j%2)),(.011,.008,.01),ink)
 for j in range(2):tube('Tiger / brow stripe',[(s*(.12+j*.105),-.12,3.017-j*.038),(s*(.105+j*.09),-.196,2.958-j*.028),(s*(.064+j*.08),-.24,2.89-j*.025)],[.014,.032,.006],ink)
egg('Tiger / nose',(0,-.398,2.55),(.102,.052,.062),ink);egg('Tiger / chin',(0,-.248,2.34),(.15,.10,.09),iv)
