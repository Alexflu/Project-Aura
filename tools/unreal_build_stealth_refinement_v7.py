"""Author lifted purple hair, clearer violet eyes and feathered shoulder ink.

Keep Face V5 geometry, its expression rig and all previous appearance assets.
"""
import hashlib
import json
from pathlib import Path
import sys

import unreal as u

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.unreal_build_stealth_refinement_v6 import SweptLocks
from tools.unreal_build_stealth_refinement_v4 import hair_geometry, FACE_SHADER
from tools.unreal_build_stealth_refinement_v3 import hair_material
from tools.unreal_build_stealth_face_hair import save_hair
from tools.unreal_build_stealth_face_tattoos import layered_material, SOURCE_FACE
from tools.stealth_tattoo_art import shader as tattoo_shader, svg as tattoo_svg

DEST='/Game/Aura/Appearance'
HAIR=f'{DEST}/SM_StealthHair_V7'
FACE_SKIN=f'{DEST}/M_StealthSkin_V8'
BODY_SKIN=f'{DEST}/M_StrikerTattooSkin_V6'


def lifted_hair(geometry_class=SweptLocks):
    geo=hair_geometry(geometry_class)
    # Unequal upward kicks rise from the existing part instead of extending
    # the same parallel sweep. Their broad roots overlap the fitted scalp.
    for controls,width,material in [
        ([(2.8,1.8,173.6),(.8,4.0,177.4),(-3.2,3.2,178.1),(-5.9,1.4,177.0)],3.8,2),
        ([(1.5,-.8,173.7),(-.8,-1.1,178.0),(-3.7,-2.8,178.7),(-5.4,-3.1,177.8)],3.0,2),
        ([(3.5,-2.5,172.9),(5.8,-2.6,176.2),(8.6,-4.0,177.0),(9.5,-4.6,175.2)],3.3,2),
        ([(.2,1.7,173.8),(-3.3,5.6,176.6),(-7.3,6.9,175.5),(-10.4,5.2,173.9)],3.5,1),
        ([(4.4,1.6,173.1),(6.8,3.4,175.0),(10.1,4.1,173.6),(12.0,2.5,174.0)],2.8,2),
    ]:
        geo.bezier_lock(controls,width,material)
    return geo


def prepare_eyes():
    lib=u.MaterialEditingLibrary
    values={'Iris Scale':1.12, 'Iris Primary Color Value':.95,
            'Iris Secondary Color Value':.62, 'Iris Shadow Details Amount':.45,
            'Iris Normal Strength':.45, 'Sclera Irritation Veins Opacity':.16}
    for side in ('L','R'):
        path=f'{DEST}/MI_StealthEye_{side}_V3'
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing eye material: '+path)
        mat=u.EditorAssetLibrary.duplicate_asset(f'{DEST}/MI_StealthEye_{side}_V2',path)
        if mat is None:
            raise RuntimeError('Missing original violet eye material')
        names={str(name) for name in lib.get_scalar_parameter_names(mat)}
        for name,value in values.items():
            if name not in names:
                raise RuntimeError('Missing eye shader parameter: '+name)
            lib.set_material_instance_scalar_parameter_value(mat,name,value)
            if abs(lib.get_material_instance_scalar_parameter_value(mat,name)-value)>1e-5:
                raise RuntimeError('Eye parameter did not update: '+name)
        lib.update_material_instance(mat)
        if not u.EditorAssetLibrary.save_loaded_asset(mat):
            raise RuntimeError('Could not save illustrated eye')
    return values


def main():
    for path in (HAIR,FACE_SKIN,BODY_SKIN,*[f'{DEST}/MI_StealthEye_{side}_V3' for side in ('L','R')]):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing asset: '+path)
    source=u.load_asset(SOURCE_FACE)
    dm,result=u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(source,u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    _,valid,head=u.GeometryScript_BoneWeights.get_bone_info(dm,'head')
    if not valid:
        raise RuntimeError('Matching head socket unavailable')
    mats=[hair_material('StealthCrown_V8',(.014,.009,.027),.95),
          hair_material('StealthVioletLocks_V8',(.35,.035,.62),.55),
          hair_material('StealthDarkLocks_V8',(.15,.021,.29),.68)]
    geometry=save_hair(lifted_hair(),head.world_transform,mats,HAIR)
    eyes=prepare_eyes()
    code=FACE_SHADER.replace('.62*face','.80*face').replace('nose*front*.20','nose*front*.50')
    code=code.replace('lips*front*.18','lips*front*.48')
    # Extend only the outer wing; inner-lid paint would distort during blinking.
    code=code.replace('float2(5.20,163.12),.065,.008','float2(5.36,163.18),.070,.008')
    layered_material(f'{DEST}/M_StealthSkin_V2',FACE_SKIN,code,
                     'Aura softened facial planes and outer eye definition',face_skin=True)
    layered_material('/Game/Aura/Wardrobe/StealthStriker/M_StrikerSkinV6',BODY_SKIN,
                     tattoo_shader(6),'Aura feathered shoulder ink and waist crest')
    (ROOT/'aura/assets/appearance/stealth-tattoo-v6.svg').write_text(tattoo_svg(6),encoding='utf-8')
    report=dict(face=f'{DEST}/SK_StealthFace_V5',hair=HAIR,face_skin=FACE_SKIN,body_skin=BODY_SKIN,
        eyes=eyes,geometry=geometry,reference_art='aura/assets/approved-direction.png',
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        tattoo_source_sha256=hashlib.sha256((ROOT/'tools/stealth_tattoo_art.py').read_bytes()).hexdigest(),
        provenance='Original procedural hair and ink; inherited Epic face/DNA/textures stay local.',
        limits='Intermediate likeness. Face geometry, eye globes and all expression controls preserved. No independent hair physics.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V7.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_REFINEMENT_V7_BUILT: '+json.dumps(report))


if __name__=='__main__':
    main()
