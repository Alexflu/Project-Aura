"""Translate the illustrated Aura palette and facial planes into the 3D rig.

New assets preserve the earlier realistic study and all animation bindings.
No painted head billboard: the graphic shading follows the actual 3D surface.
"""
import hashlib
import json
from pathlib import Path
import sys

import unreal as u

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.unreal_build_stealth_face_tattoos import SOURCE_FACE, layered_material
from tools.unreal_build_stealth_face_hair import save_hair
from tools.unreal_build_stealth_refinement_v8 import face_shader as previous_face_shader
from tools.stealth_illustrated_hair import hair_geometry, hair_materials
from tools.stealth_tattoo_art import shader as tattoo_shader

DEST='/Game/Aura/Appearance'
FACE=f'{DEST}/SK_StealthFace_V7'
HAIR=f'{DEST}/SM_StealthHair_V10'
SKIN=f'{DEST}/M_StealthSkin_V10'
BODY=f'{DEST}/M_StrikerTattooSkin_V8'

TONE_SHADER='''
float light=dot(normalize(N),normalize(float3(.70,.38,.60)));
float shade=.52+.28*smoothstep(-.25,.15,light)+.20*smoothstep(.48,.82,light);
float3 shadow=float3(.98,.87,.97);
return Color*lerp(shadow,float3(1,1,1),smoothstep(-.22,.82,light))*shade*1.1;
'''


def face_color():
    code=previous_face_shader()
    code=code.replace('float3(.3465,.168,.12)','float3(.63,.34,.235)')
    code=code.replace('.82*face*(1-max(lips,eyes))','.92*face*(1-max(lips*.75,max(eyes*.50,nose*.55)))')
    code=code.replace('lerp(BaseColor,skin,','lerp(BaseColor*float3(1.81818,2.02381,1.95833),skin,')
    code=code.replace('nose*front*.58','nose*front*.40')
    code=code.replace('lips*front*.66','lips*front*.55')
    code=code.replace('float3(.33,.154,.127)','float3(.52,.245,.19)')
    # Preserve the original folding lid and lashes. Rest-space strokes across
    # the fold distorted during a fully closed blink; keep only the outer wing.
    code=code.replace('return color;','return color*.5;')
    return code


def body_color():
    return tattoo_shader(7).replace('return lerp(BaseColor,',
        'return lerp(lerp(BaseColor*float3(1.81818,2.02381,1.95833),float3(.63,.34,.235),.92),').replace(
        'saturate(ink)*.96);','saturate(ink)*.96)*.5;')


def matte_finish(mat):
    lib=u.MaterialEditingLibrary
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
    for value,prop in ((.92,u.MaterialProperty.MP_ROUGHNESS),(.04,u.MaterialProperty.MP_SPECULAR)):
        node=lib.create_material_expression(mat,u.MaterialExpressionConstant);node.r=value
        if not lib.connect_material_property(node,'',prop):raise RuntimeError('Could not apply matte finish')


def graphic_shading(path):
    """Three soft-edged tone bands, evaluated from the animated world normal."""
    mat=u.load_asset(path)
    lib=u.MaterialEditingLibrary
    base=lib.get_material_property_input_node(mat,u.MaterialProperty.MP_BASE_COLOR)
    output=lib.get_material_property_input_node_output_name(mat,u.MaterialProperty.MP_BASE_COLOR)
    normal=lib.create_material_expression(mat,u.MaterialExpressionPixelNormalWS)
    custom=lib.create_material_expression(mat,u.MaterialExpressionCustom)
    custom.set_editor_property('description','Aura illustrated surface tones')
    custom.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    entries=[]
    for name in ('Color','N'):
        entry=u.CustomInput();entry.set_editor_property('input_name',name);entries.append(entry)
    custom.set_editor_property('inputs',entries)
    custom.set_editor_property('code',TONE_SHADER)
    for a,out,b,inp in ((base,output,custom,'Color'),(normal,'',custom,'N')):
        if not lib.connect_material_expressions(a,out,b,inp):
            raise RuntimeError('Could not connect illustrated tone shading')
    if not lib.connect_material_property(custom,'',u.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError('Could not connect illustrated surface output')
    matte_finish(mat)
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):
        raise RuntimeError('Could not save graphic shading')


def prepare_eyes():
    lib=u.MaterialEditingLibrary
    values={'Iris Scale':1.20,'Iris Primary Color Value':1.15,
            'Iris Secondary Color Value':.78,'Iris Shadow Details Amount':.20,
            'Iris Normal Strength':.18,'Sclera Normal Strength':.20,
            'Sclera Irritation Veins Opacity':.05,'Pupil Dilation':.72}
    for side in ('L','R'):
        path=f'{DEST}/MI_StealthEye_{side}_V4'
        mat=u.EditorAssetLibrary.duplicate_asset(f'{DEST}/MI_StealthEye_{side}_V3',path)
        if mat is None:raise RuntimeError('Missing V3 violet eye')
        names={str(name) for name in lib.get_scalar_parameter_names(mat)}
        for name,value in values.items():
            if name not in names:raise RuntimeError('Missing eye parameter: '+name)
            lib.set_material_instance_scalar_parameter_value(mat,name,value)
            if abs(lib.get_material_instance_scalar_parameter_value(mat,name)-value)>1e-5:
                raise RuntimeError('Eye parameter did not update: '+name)
        lib.update_material_instance(mat)
        if not u.EditorAssetLibrary.save_loaded_asset(mat):raise RuntimeError('Could not save eye')
    return values


def main():
    for path in (FACE,HAIR,SKIN,BODY,*[f'{DEST}/MI_StealthEye_{s}_V4' for s in ('L','R')]):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing asset: '+path)
    face=u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE,FACE)
    if face is None or not u.AuraAppearanceTools.add_stealth_face_morph(face,7):
        raise RuntimeError('Could not author protected illustrated face')
    if not u.EditorAssetLibrary.save_loaded_asset(face):raise RuntimeError('Could not save face')
    dm,result=u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(u.load_asset(SOURCE_FACE),u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    _,valid,head=u.GeometryScript_BoneWeights.get_bone_info(dm,'head')
    if not valid:raise RuntimeError('Missing fitted head frame')
    geometry=save_hair(hair_geometry(),head.world_transform,hair_materials(),HAIR)
    hair=u.load_asset(HAIR);hair.set_editor_property('allow_cpu_access',True)
    if not u.EditorAssetLibrary.save_loaded_asset(hair):raise RuntimeError('Could not save moving hair')
    layered_material(f'{DEST}/M_StealthSkin_V2',SKIN,face_color(),'Aura illustrated facial planes',face_skin=True)
    graphic_shading(SKIN)
    # Use the same warm palette on the neck/body while retaining original ink.
    layered_material('/Game/Aura/Wardrobe/StealthStriker/M_StrikerSkinV6',BODY,body_color(),
                     'Aura illustrated skin and original flowing ink')
    graphic_shading(BODY)
    eyes=prepare_eyes()
    report=dict(face=FACE,hair=HAIR,face_skin=SKIN,body_skin=BODY,eyes=eyes,geometry=geometry,
        reference_art=['aura/assets/approved-direction.png','aura/assets/aura-illustrated-rig/head.png'],
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        hair_source_sha256=hashlib.sha256((ROOT/'tools/stealth_illustrated_hair.py').read_bytes()).hexdigest(),
        provenance='Original procedural geometry and graphic shading. Epic-derived face/DNA stay local.',
        limits='Intermediate stylization on the fitted rig. Matte lighting plus a fixed graphic fill preserves partial scene shading. Hair uses bounded secondary motion.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V9.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_REFINEMENT_V9_BUILT: '+json.dumps(report))


if __name__=='__main__':main()
