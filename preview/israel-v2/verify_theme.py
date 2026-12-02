import bpy,json
from pathlib import Path
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'israel.blend'),use_scripts=False)
assert not any(o.type=='FONT' for o in bpy.data.objects)
pieces={}
for prefix,n in {'Ashlar / course': 17, 'Olive / folded': 16, 'Olive / ripe fruit': 4, 'Star / brass': 6}.items():
 g=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(g)==n,(prefix,len(g),n);static=prefix.startswith('Crane');assert all((o.parent is None if static else o.parent is not None and o.parent.name=='Lid_Hinge') for o in g);coords=[o.matrix_world@v.co for o in g for v in o.data.vertices];pieces[prefix]=dict(count=n,z_range=[min(v.z for v in coords),max(v.z for v in coords)]);assert static or min(v.z for v in coords)>1.94
(R/'theme-check.json').write_text(json.dumps(pieces,indent=2));print(pieces)
