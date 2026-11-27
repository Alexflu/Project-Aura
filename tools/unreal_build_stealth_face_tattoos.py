"""Author Face V2 and original skin-bound ink with UE Editor Python.

Run after compiling the editor module. Existing face, hair, outfit, textures,
DNA and material versions are preserved. Generated Epic-derived assets stay local.
"""
import hashlib
import json
from pathlib import Path
import sys

import unreal as u

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.stealth_tattoo_art import shader as tattoo_shader, svg as tattoo_svg

DEST='/Game/Aura/Appearance'
FACE=f'{DEST}/SK_StealthFace_V2'
FACE_SKIN=f'{DEST}/M_StealthSkin_V3'
BODY_SKIN=f'{DEST}/M_StrikerTattooSkin_V1'
SOURCE_FACE='/Game/MetaHumans/AuraPrototype_Ada/Face/SKM_AuraPrototype_Ada_FaceMesh'

FACE_SHADER='''
struct FaceInk {
    float segment(float2 p,float2 a,float2 b,float r) {
        float2 v=b-a;
        return length(p-a-v*saturate(dot(p-a,v)/max(dot(v,v),1e-8)))-r;
    }
};
FaceInk ink;
float x=abs(P.x);
float front=smoothstep(7.5,9,P.y);
float face=smoothstep(149,152,P.z)*front;
// HLSL pow on a negative base can become NaN even with exponent four.
float lips=exp(-pow(abs(P.x/3.7),4)-pow(abs((P.z-155.4)/1.0),4));
float brows=exp(-pow(abs((x-3.3)/2.2),4)-pow(abs((P.z-165)/.9),4));
float eyes=exp(-pow(abs((x-3.2)/1.9),4)-pow(abs((P.z-162.4)/1.2),4));
float keep=max(lips,max(brows,eyes));
float3 color=lerp(BaseColor,float3(.3465,.168,.12),.36*face*(1-keep));
float2 q=float2(x,P.z);
float d=10;
d=min(d,ink.segment(q,float2(1.65,162.52),float2(2.2,163.00),.045));
d=min(d,ink.segment(q,float2(2.2,163.00),float2(3.25,163.18),.060));
d=min(d,ink.segment(q,float2(3.25,163.18),float2(4.45,162.73),.070));
d=min(d,ink.segment(q,float2(4.45,162.73),float2(5.05,163.02),.045));
float aa=max(fwidth(q.x)+fwidth(q.y),.012);
float liner=(1-smoothstep(-aa,aa,d))*front;
return lerp(color,float3(.018,.011,.027),liner*.84);
'''


def layered_material(source,path,code,label,face_skin=None):
    if u.EditorAssetLibrary.does_asset_exist(path):
        raise RuntimeError(f'Preserving existing material: {path}')
    mat=u.EditorAssetLibrary.duplicate_asset(source,path)
    if mat is None:
        raise RuntimeError(f'Missing source material: {source}')
    lib=u.MaterialEditingLibrary
    base=lib.get_material_property_input_node(mat,u.MaterialProperty.MP_BASE_COLOR)
    output=lib.get_material_property_input_node_output_name(mat,u.MaterialProperty.MP_BASE_COLOR)
    if base is None:
        raise RuntimeError('Expected an authored base-color expression')
    position=lib.create_material_expression(mat,u.MaterialExpressionPreSkinnedPosition)
    interp=lib.create_material_expression(mat,u.MaterialExpressionVertexInterpolator)
    custom=lib.create_material_expression(mat,u.MaterialExpressionCustom)
    custom.set_editor_property('description',label)
    custom.set_editor_property('code',code)
    custom.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    inputs=[]
    for name in ('P','BaseColor'):
        entry=u.CustomInput()
        entry.set_editor_property('input_name',name)
        inputs.append(entry)
    custom.set_editor_property('inputs',inputs)
    for a,out,b,inp in ((position,'',interp,'VS'),(interp,'',custom,'P'),(base,output,custom,'BaseColor')):
        if not lib.connect_material_expressions(a,out,b,inp):
            raise RuntimeError(f'Invalid shader connection: {b.get_class().get_name()}.{inp}')
    if not lib.connect_material_property(custom,'',u.MaterialProperty.MP_BASE_COLOR):
        raise RuntimeError('Could not connect the finished skin color')
    lib.set_material_usage(mat,u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    is_face = path==FACE_SKIN if face_skin is None else face_skin
    if is_face:
        lib.set_material_usage(mat,u.MaterialUsage.MATUSAGE_MORPH_TARGETS)
        # A restrained graphic fill keeps the far cheek readable in the
        # transparent stage's hard light. Fade it out before the neck seam.
        fill=lib.create_material_expression(mat,u.MaterialExpressionCustom)
        fill.set_editor_property('description','Aura soft face fill')
        fill.set_editor_property('code','return Color * .06 * smoothstep(149,152,P.z);')
        fill.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
        inputs=[]
        for name in ('P','Color'):
            entry=u.CustomInput();entry.set_editor_property('input_name',name);inputs.append(entry)
        fill.set_editor_property('inputs',inputs)
        if not (lib.connect_material_expressions(interp,'',fill,'P') and
                lib.connect_material_expressions(custom,'',fill,'Color') and
                lib.connect_material_property(fill,'',u.MaterialProperty.MP_EMISSIVE_COLOR)):
            raise RuntimeError('Could not connect face fill')
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):
        raise RuntimeError('Could not save '+path)


def main():
    for path in (FACE,FACE_SKIN,BODY_SKIN):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing study: '+path)
    face=u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE,FACE)
    if face is None or not u.AuraAppearanceTools.add_stealth_face_morph(face,2):
        raise RuntimeError('Could not author the reversible V2 face shape')
    if not u.EditorAssetLibrary.save_loaded_asset(face):
        raise RuntimeError('Could not save the face shape')
    finish_materials()


def finish_materials():
    layered_material(f'{DEST}/M_StealthSkin_V2',FACE_SKIN,FACE_SHADER,'Aura illustrated face definition')
    layered_material('/Game/Aura/Wardrobe/StealthStriker/M_StrikerSkinV6',BODY_SKIN,
                     tattoo_shader(),'Aura original shoulder and waist ink')
    drawing=ROOT/'aura/assets/appearance/stealth-tattoo.svg'
    drawing.parent.mkdir(parents=True,exist_ok=True)
    drawing.write_text(tattoo_svg(),encoding='utf-8')
    report=dict(face=FACE,face_skin=FACE_SKIN,body_skin=BODY_SKIN,source_face=SOURCE_FACE,
        reference_art='aura/assets/approved-direction.png',
        tattoo_art='tools/stealth_tattoo_art.py',
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        tattoo_source_sha256=hashlib.sha256((ROOT/'tools/stealth_tattoo_art.py').read_bytes()).hexdigest(),
        provenance='Original vector ink and shader code; duplicated face/DNA and baked textures remain Epic-derived local assets.',
        limits='Intermediate face and ink study, requires rendered expression/pose checks. Eye sockets, neck and source expression rig retained. No new hair physics or audio features.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-face-tattoos-V1.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_FACE_TATTOOS_BUILT: '+json.dumps(report))


if __name__=='__main__':
    main()
