"""Author a graphic, quietly confident Face V11/Skin V14 with layered Hair V14.

Run in UE Editor Python after the accepted V12 appearance author. New assets
preserve all earlier studies. Tattoo V10, Eye V4, the original facial rig,
neck, folding lids and voice/mouth/expression controls remain unchanged.
"""
import hashlib
import json
from pathlib import Path
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.unreal_build_stealth_face_tattoos import SOURCE_FACE
from tools.unreal_build_stealth_face_hair import save_hair
from tools.unreal_build_stealth_refinement_v12 import face_color as previous_face
from tools.unreal_build_stealth_refinement_v10 import skin_material

DEST = '/Game/Aura/Appearance'
FACE = f'{DEST}/SK_StealthFace_V11'
HAIR = f'{DEST}/SM_StealthHair_V14'
SKIN = f'{DEST}/M_StealthSkin_V14'
PREVIOUS_SKIN = f'{DEST}/M_StealthSkin_V13'
BODY = f'{DEST}/M_StrikerTattooSkin_V10'
EYES = [f'{DEST}/MI_StealthEye_{side}_V4' for side in ('L', 'R')]


def replace_once(code, old, new):
    if code.count(old) != 1:
        raise RuntimeError('Expected one inherited facial treatment: '+old)
    return code.replace(old, new)


def face_color():
    code = previous_face()
    # Clear the diffuse photographic lip patch before adding a narrower warm
    # tint. Both fields follow the existing pre-skinned surface; no hard mouth
    # line spans the opening and no expression or jaw curve is changed.
    code = replace_once(code,
        'color=lerp(color,float3(.65,.38,.30),lips*front*.82);', '''
color=lerp(color,skin,lips*front*.84);
float lipTint=exp(-pow(abs(P.x/3.2),4)-pow(abs((P.z-155.4)/.62),4));
color=lerp(color,float3(.57,.295,.235),lipTint*front*.60);
''')
    # A small soft under-nose plane replaces the diffuse baked nasal contrast.
    # This is color treatment on the actual nose, not a normal-map parameter.
    code = replace_once(code, 'color=lerp(color,skin,nose*front*.88);', '''
color=lerp(color,skin,nose*front*.96);
float nosePlane=exp(-pow(abs(P.x/.65),4)-pow(abs((P.z-158.5)/.28),4));
color=lerp(color,float3(.59,.33,.25),nosePlane*front*.22);
''')
    # Straighter, tapered brows reduce the peaked resting shape. The outer
    # eyeliner wing and the folding lid/lash region remain exactly as before.
    for old, new in (
        ('brow=min(brow,ink.segment(q,float2(1.55,164.12),float2(2.5,164.58),.085,.16));',
         'brow=min(brow,ink.segment(q,float2(1.6,164.18),float2(2.65,164.54),.065,.12));'),
        ('brow=min(brow,ink.segment(q,float2(2.5,164.58),float2(3.6,165.02),.16,.14));',
         'brow=min(brow,ink.segment(q,float2(2.65,164.54),float2(3.75,164.86),.12,.105));'),
        ('brow=min(brow,ink.segment(q,float2(3.6,165.02),float2(5.05,164.75),.14,.012));',
         'brow=min(brow,ink.segment(q,float2(3.75,164.86),float2(5.1,164.68),.105,.008));'),
    ):
        code = replace_once(code, old, new)
    return code


def package_hash(path):
    package = ROOT/'unreal/AuraBody/Content'/(path.removeprefix('/Game/')+'.uasset')
    if not package.is_file():
        raise RuntimeError('Expected a saved source package: '+str(package))
    return hashlib.sha256(package.read_bytes()).hexdigest()


def main():
    from tools.stealth_illustrated_hair_v5 import hair_geometry, hair_materials

    face_code = face_color()
    for path in (FACE, HAIR, SKIN):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing study: '+path)
    dependencies = [SOURCE_FACE, PREVIOUS_SKIN, BODY, *EYES]
    for path in dependencies:
        if not u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Missing previous appearance dependency: '+path)
    source_hashes = {path:package_hash(path) for path in dependencies}
    face = u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE, FACE)
    if face is None or not u.AuraAppearanceTools.add_stealth_face_morph(face, 11):
        raise RuntimeError('Could not author bounded V11 face')
    if not u.EditorAssetLibrary.save_loaded_asset(face):
        raise RuntimeError('Could not save face')
    dm, result = u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(
        u.load_asset(SOURCE_FACE), u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(),
        u.GeometryScriptMeshReadLOD())
    if result != u.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError('Could not read original face/head frame')
    _, valid, head = u.GeometryScript_BoneWeights.get_bone_info(dm, 'head')
    if not valid:
        raise RuntimeError('Missing original head frame')
    geometry = save_hair(hair_geometry(), head.world_transform, hair_materials(), HAIR)
    hair = u.load_asset(HAIR)
    hair.set_editor_property('allow_cpu_access', True)
    if not u.EditorAssetLibrary.save_loaded_asset(hair):
        raise RuntimeError('Could not save moving hair')
    skin_material(PREVIOUS_SKIN, SKIN, face_code)
    if any(package_hash(path) != digest for path, digest in source_hashes.items()):
        raise RuntimeError('A previous appearance source package changed')
    report = dict(face=FACE, hair=HAIR, face_skin=SKIN, body_skin=BODY,
        eye_version='V4', geometry=geometry, source_package_sha256=source_hashes,
        face_changes='Small unequal mouth-corner lift, flatter lower-cheek transition and restrained nasal-base narrowing; full morph remains bounded to 2.8 cm.',
        skin_changes='Narrow warm lip tint, softened baked nose contrast, soft under-nose color plane and straighter tapered brows; prior outer wing unchanged.',
        reference_art=['aura/assets/approved-direction.png', 'aura/assets/aura-illustrated-rig/head.png'],
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        hair_source_sha256=hashlib.sha256((ROOT/'tools/stealth_illustrated_hair_v5.py').read_bytes()).hexdigest(),
        provenance='Original procedural facial treatment and layered hair; copied face/DNA remain Epic-derived local assets.',
        preserved='Prior eye dimensions/pivots, folding lids/lashes, neck, skeleton/DNA, expression controls, Tattoo V10 and Eye V4. No voice, mouth-amplitude or collar-color change.',
        limits='Intermediate likeness. Native speaking, smile, blink/gaze and visual checks remain required. Bounded hair motion is not hair collision simulation.')
    destination = ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V13.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2), encoding='utf-8')
    u.log('AURA_REFINEMENT_V13_BUILT: '+json.dumps(report))


if __name__ == '__main__':
    main()
