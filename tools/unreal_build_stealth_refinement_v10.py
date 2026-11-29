"""Author sharper illustrated proportions and broken violet spikes.

Run in UE Editor Python after the V9 study. Previous assets remain available.
The fitted skeleton, DNA, mouth and expression controls are retained.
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
from tools.unreal_build_stealth_refinement_v9 import face_color as old_face, body_color as old_body, TONE_SHADER
from tools.stealth_illustrated_hair_v2 import hair_geometry, hair_materials

DEST='/Game/Aura/Appearance'
FACE=f'{DEST}/SK_StealthFace_V8'
HAIR=f'{DEST}/SM_StealthHair_V11'
SKIN=f'{DEST}/M_StealthSkin_V11'
BODY=f'{DEST}/M_StrikerTattooSkin_V9'


def warm_palette(code):
    return code.replace('float3(.63,.34,.235)','float3(.72,.44,.32)').replace(
        'float3(1.81818,2.02381,1.95833)','float3(2.07792,2.61905,2.66667)')


def face_color():
    code=warm_palette(old_face())
    code=code.replace('float3(.52,.245,.19)','float3(.61,.35,.28)')
    # Define only the outer wing; strokes across the folding lid were rejected
    # in the prior blink review. Geometry and original lashes define that edge.
    code=code.replace('float2(4.55,162.72),.035,.065','float2(4.55,162.72),.045,.085')
    code=code.replace('float2(5.36,163.18),.070,.008','float2(5.65,163.35),.085,.008')
    return code


def body_color():
    return warm_palette(old_body())


ILLUSTRATED_TONES=TONE_SHADER.replace('.52+.28*smoothstep','.60+.20*smoothstep').replace(
    'float3(.98,.87,.97)','float3(.98,.89,.93)')


def skin_material(source,path,code):
    if u.EditorAssetLibrary.does_asset_exist(path):
        raise RuntimeError('Preserving existing material: '+path)
    mat=u.EditorAssetLibrary.duplicate_asset(source,path)
    if mat is None:raise RuntimeError('Missing prior skin: '+source)
    lib=u.MaterialEditingLibrary
    color=lib.get_material_property_input_node(mat,u.MaterialProperty.MP_BASE_COLOR)
    fill=lib.get_material_property_input_node(mat,u.MaterialProperty.MP_EMISSIVE_COLOR)
    if not isinstance(color,u.MaterialExpressionCustom) or not isinstance(fill,u.MaterialExpressionCustom):
        raise RuntimeError('Expected the authored graphic skin inputs')
    color.set_editor_property('code',code)
    fill.set_editor_property('code',ILLUSTRATED_TONES)
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):raise RuntimeError('Could not save '+path)


def main():
    for path in (FACE,HAIR,SKIN,BODY):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving previous study: '+path)
    face=u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE,FACE)
    if face is None or not u.AuraAppearanceTools.add_stealth_face_morph(face,8):
        raise RuntimeError('Could not author bounded V8 face')
    if not u.EditorAssetLibrary.save_loaded_asset(face):raise RuntimeError('Could not save face')
    dm,result=u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(u.load_asset(SOURCE_FACE),u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    _,valid,head=u.GeometryScript_BoneWeights.get_bone_info(dm,'head')
    if not valid:raise RuntimeError('Missing original head frame')
    geometry=save_hair(hair_geometry(),head.world_transform,hair_materials(),HAIR)
    hair=u.load_asset(HAIR);hair.set_editor_property('allow_cpu_access',True)
    if not u.EditorAssetLibrary.save_loaded_asset(hair):raise RuntimeError('Could not save moving hair')
    skin_material(f'{DEST}/M_StealthSkin_V10',SKIN,face_color())
    skin_material(f'{DEST}/M_StrikerTattooSkin_V8',BODY,body_color())
    report=dict(face=FACE,hair=HAIR,face_skin=SKIN,body_skin=BODY,eye_version='V4',geometry=geometry,
        reference_art=['aura/assets/approved-direction.png','aura/assets/aura-illustrated-rig/head.png'],
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        hair_source_sha256=hashlib.sha256((ROOT/'tools/stealth_illustrated_hair_v2.py').read_bytes()).hexdigest(),
        provenance='Original procedural face morph, hair and skin shading; copied face/DNA remain Epic-derived local assets.',
        limits='Intermediate likeness. Eye-region changes require native blink/gaze inspection. Existing bounded hair motion, not collision simulation.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V10.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_REFINEMENT_V10_BUILT: '+json.dumps(report))


if __name__=='__main__':main()
