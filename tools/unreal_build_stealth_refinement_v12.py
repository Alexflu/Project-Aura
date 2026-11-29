"""Author quieter facial planes and layered fringe on the preserved Aura rig.

Face V10, Hair V13 and Skin V13 are new assets. Tattoo V10 and Eye V4 stay
unchanged. Run in Editor Python after the V11 appearance author.
"""
import hashlib
import json
from pathlib import Path
import sys

import unreal as u

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.unreal_build_stealth_face_tattoos import SOURCE_FACE
from tools.unreal_build_stealth_face_hair import save_hair
from tools.unreal_build_stealth_refinement_v11 import face_color as old_face
from tools.unreal_build_stealth_refinement_v10 import skin_material
from tools.stealth_illustrated_hair_v4 import hair_geometry,hair_materials

DEST='/Game/Aura/Appearance'
FACE=f'{DEST}/SK_StealthFace_V10'
HAIR=f'{DEST}/SM_StealthHair_V13'
SKIN=f'{DEST}/M_StealthSkin_V13'


def face_color():
    code=old_face()
    # Reduce inherited photographic feature contrast before applying the
    # existing skin-bound brow/outer wing. Keep folding lids and lashes intact.
    for old,new in (
        ('.92*face*(1-max(lips*.75,max(eyes*.50,nose*.55)))',
         '.97*face*(1-max(lips*.35,max(eyes*.50,nose*.15)))'),
        ('nose*front*.40','nose*front*.88'),
        ('lips*front*.55','lips*front*.82'),
        ('float3(.61,.35,.28)','float3(.65,.38,.30)'),
    ):
        if code.count(old)!=1:
            raise RuntimeError('Expected one inherited facial treatment: '+old)
        code=code.replace(old,new)
    return code


def main():
    face_code=face_color()
    for path in (FACE,HAIR,SKIN):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing study: '+path)
    face=u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE,FACE)
    if face is None or not u.AuraAppearanceTools.add_stealth_face_morph(face,10):
        raise RuntimeError('Could not author bounded V10 face')
    if not u.EditorAssetLibrary.save_loaded_asset(face):
        raise RuntimeError('Could not save face')
    dm,result=u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(u.load_asset(SOURCE_FACE),u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    _,valid,head=u.GeometryScript_BoneWeights.get_bone_info(dm,'head')
    if not valid:raise RuntimeError('Missing original head frame')
    geometry=save_hair(hair_geometry(),head.world_transform,hair_materials(),HAIR)
    hair=u.load_asset(HAIR)
    hair.set_editor_property('allow_cpu_access',True)
    if not u.EditorAssetLibrary.save_loaded_asset(hair):raise RuntimeError('Could not save moving hair')
    skin_material(f'{DEST}/M_StealthSkin_V12',SKIN,face_code)
    report=dict(face=FACE,hair=HAIR,face_skin=SKIN,body_skin=f'{DEST}/M_StrikerTattooSkin_V10',
        eye_version='V4',geometry=geometry,
        reference_art=['aura/assets/approved-direction.png','aura/assets/aura-illustrated-rig/head.png'],
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        hair_source_sha256=hashlib.sha256((ROOT/'tools/stealth_illustrated_hair_v4.py').read_bytes()).hexdigest(),
        provenance='Original procedural cheek/lip shape, layered hair and skin treatment; copied face/DNA remain Epic-derived local assets.',
        limits='Intermediate likeness. V8 eye fit, V9 chin and original expression controls retained. Bounded hair motion, not hair collision simulation.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V12.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_REFINEMENT_V12_BUILT: '+json.dumps(report))


if __name__=='__main__':main()
