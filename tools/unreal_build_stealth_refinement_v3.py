"""Author the next original Stealth Striker hair, face and ink study in UE.

Separate assets preserve prior versions, the fitted rig and all motion systems.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.unreal_build_stealth_face_hair import HairGeometry,scalp,save_hair,vec
from tools.unreal_build_stealth_face_tattoos import layered_material,FACE_SHADER,SOURCE_FACE
from tools.stealth_tattoo_art import shader as tattoo_shader,svg as tattoo_svg

DEST='/Game/Aura/Appearance'
FACE=f'{DEST}/SK_StealthFace_V3'
HAIR=f'{DEST}/SM_StealthHair_V3'
FACE_SKIN=f'{DEST}/M_StealthSkin_V4'
BODY_SKIN=f'{DEST}/M_StrikerTattooSkin_V2'


class SculptedLocks(HairGeometry):
    def bezier_lock(self,controls,width,material=1):
        path=[]
        for i in range(21):
            t=i/20; weights=((1-t)**3,3*(1-t)**2*t,3*(1-t)*t*t,t**3)
            path.append(tuple(sum(p[k]*w for p,w in zip(controls,weights)) for k in range(3)))
        self.lock(path,width,material,thickness=.34)


def hair_material(name,tip,start):
    path=f'{DEST}/M_{name}'
    if u.EditorAssetLibrary.does_asset_exist(path):
        return u.load_asset(path)
    lib=u.MaterialEditingLibrary
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_'+name,DEST,u.Material,u.MaterialFactoryNew())
    uv=lib.create_material_expression(mat,u.MaterialExpressionTextureCoordinate)
    color=lib.create_material_expression(mat,u.MaterialExpressionCustom)
    entry=u.CustomInput();entry.set_editor_property('input_name','UV')
    color.set_editor_property('inputs',[entry])
    color.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    color.set_editor_property('code',f'''
float t=saturate(UV.y);
float dye=smoothstep({start},.98,t);
float fiber=pow(saturate(.5+.5*cos(UV.x*100.531+sin(t*4)*.35)),16);
float edge=pow(abs(cos(UV.x*6.283)),12);
float3 base=lerp(float3(.004,.003,.009),float3({tip[0]},{tip[1]},{tip[2]}),dye);
return base+float3(.018,.009,.030)*(fiber*.18+edge*.25)*sin(3.14159*t);
''')
    if not lib.connect_material_expressions(uv,'',color,'UV'):
        raise RuntimeError('Could not connect hair strand coordinates')
    lib.connect_material_property(color,'',u.MaterialProperty.MP_BASE_COLOR)
    for value,prop in ((.67,u.MaterialProperty.MP_ROUGHNESS),(.12,u.MaterialProperty.MP_SPECULAR)):
        node=lib.create_material_expression(mat,u.MaterialExpressionConstant);node.r=value
        lib.connect_material_property(node,'',prop)
    mat.set_editor_property('two_sided',True)
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):raise RuntimeError('Could not save hair shader')
    return mat


def hair_geometry(geometry_class=SculptedLocks):
    geo=geometry_class()
    points=[];triangles=[];uv=[];rows=18;columns=64
    for row in range(rows):
        for j in range(columns):
            phi=j*2*math.pi/columns;front=max(0,math.cos(phi))
            end=2.06-1.12*front**2
            theta=.015+row/(rows-1)*(end-.015)
            points.append(scalp(theta,phi));uv.append((j/columns,.2*row/(rows-1)))
            if row:
                a=(row-1)*columns+j;b=(row-1)*columns+(j+1)%columns;c=row*columns+j;d=row*columns+(j+1)%columns
                triangles.extend(((a,b,c),(b,d,c)))
    geo.append(points,triangles,uv,0)
    # Rear layers turn in different directions and end at staggered lengths,
    # giving a jagged nape instead of evenly spaced comb-like side points.
    for layer in range(3):
        for j in range(13):
            phi=math.radians(68+j*224/12)+.07*math.sin(j*2.7+layer)
            first=.38+layer*.27;end=1.58+layer*.24+.18*math.sin(j*1.93+layer)
            path=[]
            for i in range(21):
                t=i/20;angle=phi+(.12+.11*math.sin(j))*math.sin(math.pi*t)
                lift=.35+.45*math.sin(math.pi*t)+(1.0+.8*math.sin(j*2.4)**2)*t**5
                p=scalp(first+(end-first)*t,angle,lift)
                path.append((p[0],p[1],p[2]+(.6+1.2*math.sin(j*1.7))*t**6))
            geo.lock(path,3.1+.4*math.sin(j*2.1)-layer*.18,1 if layer else 2,thickness=.31)
    # Reference direction: a long diagonal sweep across the viewer's left eye,
    # a shorter open temple on the tattoo side, and no central curtain of strips.
    fringe=[
        ([(4.6,2.8,173.4),(3.8,8.5,176),(-5.8,13,171),(-9.2,10.1,164.2)],3.6,2),
        ([(3.4,3.4,174),(1.8,10,175.5),(-3.7,13.5,167),(-5.3,12.6,160.7)],3.15,1),
        ([(2.2,3.1,174),(-.8,9.8,174.7),(-5.7,13.2,167),(-7.8,11.5,161.9)],3.2,2),
        ([(4.8,4.0,172.7),(3.0,10.0,174.8),(-.5,13.5,168.2),(-2.5,12.8,162.0)],2.5,2),
        ([(.8,2.8,174.2),(-3.3,8.0,175.0),(-8.2,11.5,168),(-10.3,9.3,165.2)],2.7,1),
        ([(5.3,3.0,172.2),(7.4,7.2,171.8),(7.8,9.2,168),(9.8,6.6,166)],2.55,2),
        ([(5.9,2.2,170.8),(8.5,5.8,170.4),(9.1,7.0,167),(11.3,4.8,167.2)],2.35,2),
        ([(6.8,1.0,168.5),(9.2,3.9,168),(9.3,4.0,164.8),(11.6,2.7,164.5)],2.25,1),
        ([(-6.9,2.3,167.5),(-9.5,6,167),(-8.5,8.5,159.8),(-10.4,6.8,157.8)],2.6,1),
        ([(-7.8,.8,165.6),(-9.5,3.9,164.7),(-9.3,4.5,158.5),(-10.6,3.8,155.9)],2.4,1),
        ([(7.8,.5,165.2),(9.8,2.7,163.8),(8.8,4,159.6),(10.5,3.2,158.2)],2.15,1),
    ]
    for controls,width,mid in fringe:geo.bezier_lock(controls,width,mid)
    # Short irregular crown clumps stay near the skull and blend into the part.
    for j in range(5):
        geo.bezier_lock([(4-j*.8,-2+j*.5,173.1),
                        (2-j*.9,-2.5+j*.4,175.3+.35*math.sin(j*2)),
                        (-5-j*.5,-3.4+j*.7,174.2+.45*math.cos(j)),
                        (-9.5+j*.3,-3+j*.8,170.6+.8*math.sin(j*1.8))],
                       3.2+.35*math.sin(j),2)
    # Fine overlapping accents break up the largest fringe planes.
    for j in range(5):
        geo.bezier_lock([(4-j*.7,4.5,173.3),(.5-j*.8,11,173),
                        (-4-j*.8,13.5,167.5),(-5.4-j*.8,12,162.6-j*.2)],
                       .65+.12*math.sin(j),2 if j%2 else 1)
    for side in (-1,1):
        for j in range(4):
            geo.bezier_lock([(side*(6.9+.4*j),.8,170-j*2.2),
                            (side*(9.6+.3*j),3.5,169-j*2.7),
                            (side*(10.3+.2*j),4.2,164-j*2.2),
                            (side*(12.1+.65*math.sin(j*2.1)),2.8,166-j*2.7)],
                           3.1+.5*math.cos(j*2),1 if j else 2)
        # Violet underlayers frame the ear and jaw rather than ending in a
        # sparse, evenly spaced ring of points at the temples.
        for j in range(3):
            geo.bezier_lock([(side*(7.4+.4*j),2.7-j*1.2,165-j*.5),
                            (side*(10.3+.3*j),6-j,162-j*.7),
                            (side*(9.2+.6*j),6.5-j,155-j*.7),
                            (side*(11.2+.8*math.sin(j*2)),4.8-j,156.2-j*1.2)],
                           2.9+.25*math.sin(j*2),1)
    return geo


def main():
    for path in (FACE,HAIR,FACE_SKIN,BODY_SKIN):
        if u.EditorAssetLibrary.does_asset_exist(path):raise RuntimeError('Preserving existing asset: '+path)
    face=u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE,FACE)
    if face is None or not u.AuraAppearanceTools.add_stealth_face_morph(face,3):
        raise RuntimeError('Could not author the V3 reversible face shape')
    if not u.EditorAssetLibrary.save_loaded_asset(face):raise RuntimeError('Could not save face')
    source=u.load_asset(SOURCE_FACE)
    dm,result=u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(source,u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    _,valid,head=u.GeometryScript_BoneWeights.get_bone_info(dm,'head')
    if not valid:raise RuntimeError('Head socket frame unavailable')
    mats=[hair_material('StealthCrown_V4',(.014,.009,.027),.95),
          hair_material('StealthVioletLocks_V4',(.34,.033,.59),.48),
          hair_material('StealthDarkLocks_V4',(.13,.019,.24),.64)]
    geo=hair_geometry();geometry=save_hair(geo,head.world_transform,mats,HAIR)
    code=FACE_SHADER.replace('.36*face*(1-keep)','.44*face*(1-keep)')
    code=code.replace('max(fwidth(q.x)+fwidth(q.y),.012)','max(.65*(fwidth(q.x)+fwidth(q.y)),.012)')
    layered_material(f'{DEST}/M_StealthSkin_V2',FACE_SKIN,code,'Aura refined face definition',face_skin=True)
    layered_material('/Game/Aura/Wardrobe/StealthStriker/M_StrikerSkinV6',BODY_SKIN,tattoo_shader(2),'Aura refined original ink')
    lib=u.MaterialEditingLibrary
    for side in ('L','R'):
        eye_path=f'{DEST}/MI_StealthEye_{side}_V2'
        if u.EditorAssetLibrary.does_asset_exist(eye_path):raise RuntimeError('Preserving existing eye material')
        eye=u.EditorAssetLibrary.duplicate_asset(f'{DEST}/MI_StealthEye_{side}_V1',eye_path)
        for name,value in [('Iris Primary Color Value',.80),('Iris Secondary Color Value',.50),('Iris Global Saturation',1.20)]:
            lib.set_material_instance_scalar_parameter_value(eye,name,value)
        lib.update_material_instance(eye)
        if not u.EditorAssetLibrary.save_loaded_asset(eye):raise RuntimeError('Could not save iris palette')
    (ROOT/'aura/assets/appearance/stealth-tattoo-v2.svg').write_text(tattoo_svg(2),encoding='utf-8')
    report=dict(face=FACE,hair=HAIR,face_skin=FACE_SKIN,body_skin=BODY_SKIN,geometry=geometry,
        reference_art='aura/assets/approved-direction.png',
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        provenance='Original procedural hair and vector ink; copied face/DNA and textures remain Epic-derived local assets.',
        limits='Intermediate interpretation. Same skeleton and expression rig; V3 uses existing eye-widen controls with blink priority. Hair has no independent physics.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V3.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_REFINEMENT_V3_BUILT: '+json.dumps(report))


if __name__=='__main__':main()
