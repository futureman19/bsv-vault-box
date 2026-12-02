import bpy,json
from pathlib import Path
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'mexico.blend'),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];objs=list(bpy.data.objects)
def family(name):return [o for o in objs if o.name.startswith(name)]
expected={'Papel / pierced banner': (7, True), 'Marigold / calyx': (12, True), 'Marigold / fluted': (36, True), 'Skull / incisor': (7, True), 'Skull / flower socket': (2, True), 'Skull / footed dish': (1, True), 'Body / long wall': (2, False)}
for n,(count,owns) in expected.items():
 matches=family(n);assert len(matches)==count and all((o.parent==lid)==owns for o in matches),(n,len(matches))
checks={n:len(family(n)) for n in expected}
assert all(len(o.data.polygons)==74 for o in family('Papel / pierced banner'))
assert all(o.data.materials[0].name=='Panel glaze' for o in family('Body / long wall')+family('Skull / footed dish'))
(R/'theme-check.json').write_text(json.dumps(checks,indent=2));print(checks)
