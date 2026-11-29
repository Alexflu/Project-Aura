"""Author pointed chin and layered crown studies without changing the voice rig."""
import hashlib
import json
from pathlib import Path
import sys

import unreal as u

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.unreal_build_stealth_face_tattoos import SOURCE_FACE
from tools.unreal_build_stealth_face_hair import save_hair
from tools.unreal_build_stealth_refinement_v10 import face_color as old_face, body_color as old_body, skin_material
from tools.stealth_illustrated_hair_v3 import hair_geometry, hair_materials

DEST='/Game/Aura/Appearance'
FACE=f'{DEST}/SK_StealthFace_V9'
HAIR=f'{DEST}/SM_StealthHair_V12'
SKIN=f'{DEST}/M_StealthSkin_V12'
BODY=f'{DEST}/M_StrikerTattooSkin_V10'


def face_color():
    # Firm the outer brow angle without adding strokes to the folding eyelid.
    code=old_face()
    code=code.replace('float2(3.6,164.79)','float2(3.6,165.02)')
    return code.replace('float2(5.02,164.39)','float2(5.05,164.75)')


def body_color():
    # The source body texture includes a warm undershirt edge which escapes its
    # chroma mask. Remove that baked clothing color only on the exposed abdomen;
    # the normal-based shading and ink applied after this tint remain intact.
    code=old_body()
    anchor='float3(.72,.44,.32),.92)'
    if code.count(anchor)!=1:
        raise RuntimeError('Expected one inherited warm skin tint')
    weight='lerp(.92,1.0,smoothstep(102,106,P.z)*(1-smoothstep(118,120,P.z))*(1-smoothstep(18,22,abs(P.x))))'
    return code.replace(anchor,'float3(.72,.44,.32),'+weight+')')


def main():
    for path in (FACE,HAIR,SKIN,BODY):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving previous study: '+path)
    face=u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE,FACE)
    if face is None or not u.AuraAppearanceTools.add_stealth_face_morph(face,9):
        raise RuntimeError('Could not author bounded V9 face')
    if not u.EditorAssetLibrary.save_loaded_asset(face):raise RuntimeError('Could not save face')
    dm,result=u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(u.load_asset(SOURCE_FACE),u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    _,valid,head=u.GeometryScript_BoneWeights.get_bone_info(dm,'head')
    if not valid:raise RuntimeError('Missing original head frame')
    geometry=save_hair(hair_geometry(),head.world_transform,hair_materials(),HAIR)
    hair=u.load_asset(HAIR);hair.set_editor_property('allow_cpu_access',True)
    if not u.EditorAssetLibrary.save_loaded_asset(hair):raise RuntimeError('Could not save moving hair')
    skin_material(f'{DEST}/M_StealthSkin_V11',SKIN,face_color())
    skin_material(f'{DEST}/M_StrikerTattooSkin_V9',BODY,body_color())
    report=dict(face=FACE,hair=HAIR,face_skin=SKIN,body_skin=BODY,eye_version='V4',geometry=geometry,
        reference_art=['aura/assets/approved-direction.png','aura/assets/aura-illustrated-rig/head.png'],
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        hair_source_sha256=hashlib.sha256((ROOT/'tools/stealth_illustrated_hair_v3.py').read_bytes()).hexdigest(),
        provenance='Original procedural shape, hair and brow treatment; copied face/DNA remain Epic-derived local assets.',
        limits='Intermediate likeness. V8 eye dimensions/pivots and original expression controls retained. Bounded hair motion, not collision simulation.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V11.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_REFINEMENT_V11_BUILT: '+json.dumps(report))


if __name__=='__main__':main()
