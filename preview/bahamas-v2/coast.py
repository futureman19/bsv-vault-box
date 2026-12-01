# Run inside author.py; distances in Blender units, front -Y.
from math import sin,cos,pi,tau
from mathutils import Vector as V
cream=mat('Warm sand / oolitic crest',(.86,.68,.44),.8)
foam=mat('Surf / sea glass',(.52,.91,.83),.28)
white=mat('Cottage / limewash',(.94,.89,.78),.54)
paint=mat('Cottage / turquoise clapboard',(.016,.40,.38),.48)
glass=mat('Cottage / shaded openings',(.012,.09,.105),.26)
bark=mat('Palm / ringed bark',(.28,.16,.075),.8)
leaf=[mat('Frond / '+str(i),c,.57) for i,c in enumerate([(.033,.19,.055),(.085,.32,.065),(.20,.39,.077)])]
def mesh(name,v,f,m,p=lid):
 me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);me.materials.append(m)
 if p:parent(o,p)
 return o
# Arc with a broad, elevated back beach and tapering hook ends.
v=[];f=[]
for i in range(81):
 t=i/80;a=-.95+4.73*t;w=.035+.36*sin(pi*t)**.62
 for u,h in [(-1,-.004),(-.75,.040),(0,.098),(.70,.070),(1,-.004)]:v.append(((1.16+w*u)*cos(a),(.52+w*u)*sin(a),2.005+h*(.5+.5*sin(pi*t))))
for i in range(80):
 for j in range(4):q=i*5+j;f.append((q,q+1,q+6,q+5))
o=mesh('Beach / curling sandbar',v,f,cream);o.data.materials.append(sand);uv(o)
for face in o.data.polygons:face.material_index=int(face.index%4 in [0,3]);face.use_smooth=True
for j in range(7):
 v=[];f=[];cx=-.94+j*.28;cy=-.61+.14*sin(j*1.4)
 for k in range(17):
  t=k/16;s=.001+.016*sin(pi*t);x=cx+.34*t;y=cy+.047*sin(pi*t)
  v.extend([(x,y-s,2.004),(x,y,2.005+s*.60),(x,y+s,2.004)])
 for k in range(16):
  for n in range(2):a=k*3+n;f.append((a,a+3,a+4,a+1))
 mesh('Surf / scalloped crest',v,f,foam)
# Rooted, tapered leaning trunks with growth rings, paired pinnae on arching rachises.
for n,(x,y,h,lean) in enumerate([(-1.11,.12,1.00,-.19),(-.33,.52,.82,.20)]):
 v=[];f=[];z=2.060
 for i in range(37):
  t=i/36;r=(.066-.034*t)*(1.11 if i%3==0 else 1);c=V((x+lean*t*t,y+.06*sin(pi*t),z+h*t))
  for j in range(10):a=tau*j/10;v.append(c+V((r*cos(a),r*sin(a),0)))
 for i in range(36):
  for j in range(10):a=i*10+j;b=i*10+(j+1)%10;f.append((a,b,b+10,a+10))
 mesh('Coconut palm / leaning trunk '+str(n+1),v,f,bark);c=V((x+lean,y,z+h));v=[];f=[]
 for k in range(10):
  a=k*2.4+n;d=V((cos(a),sin(a),0));s=V((-sin(a),cos(a),0));L=(.44+.12*sin(k*1.4))*h
  def spine(t):return c+d*(L*t)+V((0,0,.23*sin(pi*t)-.12*t+.08*(k%2)*t))
  for j in range(11):
   t=j/11;p=spine(t);p2=spine((j+1)/11);b=len(v);v.extend([p-s*.009,p+s*.009,p2+s*.008,p2-s*.008]);f.append((b,b+1,b+2,b+3))
   for side in [-1,1]:
    b=len(v);width=.04+.11*sin(pi*t)**.75;tip=p+d*.080+s*side*width+V((0,0,-.045-.085*sin(pi*t)));v.extend([p,p2,(p+tip)*.5+d*.027+V((0,0,.014)),tip]);f.extend([(b,b+1,b+2),(b+1,b+3,b+2),(b+3,b,b+2)])
 o=mesh('Coconut palm / pinnate canopy '+str(n+1),v,f,leaf[n]);o.data.materials.append(leaf[2]);
 for face in o.data.polygons:face.material_index=int(face.index//77%3==0)
 for j in range(3):stone('Coconut / fruit',c+V((.054*cos(2*j),.054*sin(2*j),-.04)),(.043,.043,.052),lid,bark,2)
# Cottage with visible white gables, roof seams, window casings and porch.
x,y=.65,.40;z=2.074
cube('Cottage / stepped foundation',(x,y,z),(.55,.39,.105),white,lid,.009)
cube('Cottage / turquoise walls',(x,y,z+.205),(.52,.35,.35),paint,lid,.009)
for i in range(5):cube('Cottage / lap siding',(x,y-.177,z+.09+i*.052),(.515,.009,.009),paint,lid,.001)
for xx in [-.156,.156]:
 cube('Cottage / window casing',(x+xx,y-.185,z+.236),(.12,.024,.14),white,lid,.003);cube('Cottage / window glass',(x+xx,y-.20,z+.236),(.086,.012,.105),glass,lid,.002)
cube('Cottage / door',(x,y-.188,z+.16),(.088,.024,.205),glass,lid,.003)
for xx in [-.26,.26]:
 a=x+xx;mesh('Cottage / triangular gable',[(a,y-.175,z+.37),(a,y+.175,z+.37),(a,y,z+.52)],[(0,1,2)],white)
for sy in [-1,1]:
 o=cube('Cottage / pitched white roof',(x,y+sy*.105,z+.437),(.61,.28,.037),white,None,.006);o.rotation_euler.x=-sy*.68;parent(o)
for sx in [-1,1]:
 cube('Rose sand band / side',(sx*1.865,0,.45),(.020,2.48,.16),sand,None,.005)
for sy in [-1,1]:cube('Rose sand band / face',(0,sy*1.245,.45),(3.72,.021,.16),sand,None,.005)
# Cast spiral shells with flared lips and ribbed whorls, seated on the four brass caps.
for sx in [-1,1]:
 for sy in [-1,1]:
  v=[];f=[]
  for i in range(29):
   t=i/28;r=.008+.067*t**1.3
   for j in range(18):
    a=tau*j/18;p=r*(1+.14*cos(8*a-t*12));v.append((sx*(1.73-.125+.246*t),sy*(1.07+p*cos(a)),2.012+p*(1+.22*cos(t*11))*sin(a)+.016*t))
  for i in range(28):
   for j in range(18):a=i*18+j;b=i*18+(j+1)%18;f.append((a,b,b+18,a+18))
  mesh('Conch / cast spiral cap',v,f,gold)
