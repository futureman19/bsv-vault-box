import bpy,json
from pathlib import Path
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'morocco.blend'),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];objs=list(bpy.data.objects)
def family(name):return [o for o in objs if o.name.startswith(name)]
expected={'Minaret / main shaft': (1, True), 'Minaret / finial orb': (3, True), 'Fountain / stepped': (1, True), 'Fountain / ochre coping': (8, True), 'Body / zellige panel': (4, False), 'Body / end zellige': (2, False), 'Lantern stud / rib': (6, False)}
for n,(count,owns) in expected.items():
 matches=family(n);assert len(matches)==count and all((o.parent==lid)==owns for o in matches),(n,len(matches))
checks={n:len(family(n)) for n in expected}
assert all(o.data.materials[0].name=='Panel glaze' for o in family('Body / zellige panel')+family('Fountain / stepped'))
assert all(o.data.materials[0].name=='Brass / warm satin' for o in family('Lantern stud / rib'))
(R/'theme-check.json').write_text(json.dumps(checks,indent=2));print(checks)
