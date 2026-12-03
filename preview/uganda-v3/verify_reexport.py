"""Re-export the reopened packed source without saving or overwriting the delivered GLB."""
import numpy as np
import bpy, json, hashlib, struct, tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
sha=lambda b: hashlib.sha256(b).hexdigest()
def inspect_glb(path):
 b=path.read_bytes();n,=struct.unpack_from('<I',b,12);d=json.loads(b[20:20+n]);raw=b[28+n:]
 def view(i):
  v=d['bufferViews'][i];o=v.get('byteOffset',0);return raw[o:o+v['byteLength']]
 def accessor(i):
  a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];buf=view(a['bufferView']);sz={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]*{5120:1,5121:1,5122:2,5123:2,5125:4,5126:4}[a['componentType']];stride=v.get('byteStride',sz);o=a.get('byteOffset',0);return np.frombuffer(b''.join(buf[o+j*stride:o+j*stride+sz] for j in range(a['count'])),dtype={5123:'<u2',5125:'<u4',5126:'<f4',5121:'u1'}[a['componentType']]).reshape(a['count'],-1)
 def node(a):
  item={k:v for k,v in a.items() if k not in ['mesh','children']};item['children']=sorted(d['nodes'][i]['name'] for i in a.get('children',[]));
  if 'mesh' in a:
   item['mesh']=[{'attributes':{k:accessor(i) for k,i in p['attributes'].items()},'indices':accessor(p['indices']),'material':d['materials'][p['material']]['name']} for p in d['meshes'][a['mesh']]['primitives']]
  return item
 nodes={a['name']:node(a) for a in d['nodes']};assert len(nodes)==len(d['nodes']);return {'nodes':nodes,'materials':d['materials'],'textures':d.get('textures',[]),'images':[(i.get('name'),sha(view(i['bufferView']))) for i in d.get('images',[])]},sha(b)
bpy.ops.wm.open_mainfile(filepath=str(R/'uganda.blend'),use_scripts=False);bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects:
 if not o.name.startswith('Studio') and o.type in {'MESH','EMPTY'}:o.select_set(True)
bpy.context.view_layer.objects.active=bpy.data.objects['Lid_Hinge']
with tempfile.TemporaryDirectory(dir=R) as tmp:
 p=Path(tmp)/'uganda.glb';assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',use_selection=True,export_apply=True,export_animations=False);a,h=inspect_glb(R/'uganda.glb');b,h2=inspect_glb(p)
 maxima={};checks={k:a[k]==b[k] for k in a if k!='nodes'};checks['node_set']=a['nodes'].keys()==b['nodes'].keys();assert checks['node_set'];exact_indices=True
 for name,n in a['nodes'].items():
  m=b['nodes'][name];pa=n.pop('mesh',[]);pb=m.pop('mesh',[]);assert n==m and len(pa)==len(pb),name
  for x,y in zip(pa,pb):
   assert x['material']==y['material'] and x['attributes'].keys()==y['attributes'].keys(),name
   ia=x['indices'].ravel();ib=y['indices'].ravel();assert ia.shape==ib.shape;exact_indices &= np.array_equal(ia,ib)
   for attr in x['attributes']:
    va=x['attributes'][attr][ia];vb=y['attributes'][attr][ib];delta=float(np.max(np.abs(va-vb)));assert np.isfinite(delta);maxima[attr]=max(maxima.get(attr,0),delta)
 checks['node_transforms_hierarchy_materials']=True;checks['indexed_triangle_attributes_within_1e-5']=max(maxima.values())<1e-5
 result=dict(delivered_sha256=h,reopened_export_sha256=h2,whole_file_identical=h==h2,equality=checks,raw_index_arrays_identical=bool(exact_indices),max_per_triangle_corner_delta=maxima,compared_nodes=len(a['nodes']),source_sha256=sha((R/'uganda.blend').read_bytes()));(R/'reexport-check.json').write_text(json.dumps(result,indent=2));print(result);assert all(checks.values()),checks
