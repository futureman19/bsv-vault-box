# Executed by author.py, in its Blender scene context.
iron=mat('Blued iron',(.062,.074,.086),.34,.83)
blue=mat('Cold glass',(.037,.074,.101),.49,.25)
bs=blue.node_tree.nodes.get('Principled BSDF');bs.inputs['Emission Color'].default_value=(.085,.15,.22,1);bs.inputs['Emission Strength'].default_value=.34
red=mat('Oxblood red enamel',(.43,.006,.012),.19,.19)
def cut(a,b):
 select(a);m=a.modifiers.new('Machined negative space','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=b;bpy.ops.object.modifier_apply(modifier=m.name)
well=cube('negative die',(0,0,2.01),(3.13,1.85,.39),wood,bevel=.045);cut(slab,well);bpy.data.objects.remove(well,do_unlink=True)
cube('Cell / cold well floor',(0,0,1.818),(3.10,1.82,.014),blue,lid,.008)
def star(name,r,z0,z1):
 v=[];f=[]
 for z in [z0,z1]:
  for i in range(10):
   a=math.pi/2+i*math.pi/5;rr=r*(.423 if i%2 else 1);v.append((rr*math.cos(a),rr*math.sin(a),z))
 f.extend([tuple(reversed(range(10))),tuple(range(10,20))]);f += [(i,(i+1)%10,(i+1)%10+10,i+10) for i in range(10)];m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update();o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);o.data.materials.append(red);return o
mask=star('inlay cutting die',.42,1.90,2.04)
for i in range(10):
 x=(i-4.5)*.298;o=cube('Cell / iron bar %02d'%(i+1),(x,0,1.946),(.058,1.88,.064),iron,lid,.014)
 if abs(x)<.4:cut(o,mask)
bpy.data.objects.remove(mask,do_unlink=True);s=star('Star / flush grille inlay',.418,1.912,1.978);parent(s);s=star('Star / front enamel',.265,0,.035);s.rotation_euler.x=math.pi/2;s.location=(0,-1.239,.74)
for sx in [-1,1]:
 for sy in [-1,1]:
  cube('Brass foot / lower',(sx*1.49,sy*.94,-.157),(.45,.38,.21),gold,bevel=.058);cube('Brass foot / collar',(sx*1.49,sy*.94,.001),(.52,.44,.2),gold,bevel=.045)
