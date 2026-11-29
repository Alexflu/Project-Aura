"""Replace triangle-sized violet patches with continuous fitted garment seams.

New V7 garment copies preserve all V6 geometry, skin weights and material slots.
"""
import hashlib
import json
from pathlib import Path
import sys
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.unreal_build_stealth_face_tattoos import layered_material

DEST='/Game/Aura/Wardrobe/StealthStriker'
FABRIC=f'{DEST}/M_StrikerContinuousSeams_V7'

SEAM_SHADER='''
float x=abs(P.x);
float front=smoothstep(2.7,3.5,P.y);
float seam=0;
// Evaluate the line on every fabric triangle. The former violet triangles
// use this same material, removing the serrated material-boundary silhouette.
float chest=smoothstep(110.8,111.8,P.z)*(1-smoothstep(131.6,132.4,P.z));
float chestDistance=abs(x-(8.5+(P.z-117)*.16));
float aa=max(.45*(fwidth(x)+.16*fwidth(P.z)),.012);
seam=max(seam,(1-smoothstep(.11-aa,.11+aa,chestDistance))*chest*front);
float leg=smoothstep(32.4,33.3,P.z)*(1-smoothstep(70.5,71.2,P.z));
float legDistance=abs(x-14.8);
seam=max(seam,(1-smoothstep(.12-aa,.12+aa,legDistance))*leg*front);
return lerp(BaseColor,float3(.20,.018,.42),saturate(seam));
'''


def apply_surface_material(mesh,fabric):
    materials=mesh.get_editor_property('materials')
    if len(materials)<4:
        raise RuntimeError('Unexpected fitted garment material layout')
    expected={1:'M_StrikerFabricV5',3:'M_StrikerViolet'}
    for slot in (1,3):
        entry=materials[slot]
        original=entry.get_editor_property('material_interface')
        if original is None or original.get_name()!=expected[slot]:
            raise RuntimeError('Unexpected surface material in slot '+str(slot))
        entry.set_editor_property('material_interface',fabric)
        # UE's Python array returns struct values; write the changed value back.
        materials[slot]=entry
    mesh.set_editor_property('materials',materials)
    for slot in (1,3):
        if mesh.get_editor_property('materials')[slot].get_editor_property('material_interface')!=fabric:
            raise RuntimeError('Surface material assignment did not persist')


def main():
    outputs=[FABRIC,f'{DEST}/SK_StrikerSurface_V7',f'{DEST}/SK_StrikerDetails_V7']
    for path in outputs:
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing asset: '+path)
    layered_material(f'{DEST}/M_StrikerFabricV5',FABRIC,SEAM_SHADER,
                     'Aura continuous fitted violet seams',face_skin=False)
    fabric=u.load_asset(FABRIC)
    for part in ('Surface','Details'):
        mesh=u.EditorAssetLibrary.duplicate_asset(f'{DEST}/SK_Striker{part}_V6',f'{DEST}/SK_Striker{part}_V7')
        if mesh is None:
            raise RuntimeError('Prepare fitted outfit V6 first')
        if part=='Surface':
            apply_surface_material(mesh,fabric)
        if not u.EditorAssetLibrary.save_loaded_asset(mesh):
            raise RuntimeError('Could not save garment: '+part)
    report=dict(surface=outputs[1],details=outputs[2],fabric=FABRIC,
        reference_art='aura/assets/approved-direction.png',geometry_changed=False,
        skin_weights_changed=False,skin_and_hardware_materials_preserved=True,
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        limits='Material refinement on the existing fitted V6 geometry; not a new body fit or cloth solver.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-seams-V7.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_SEAMS_V7_BUILT: '+json.dumps(report))


if __name__=='__main__':
    main()
