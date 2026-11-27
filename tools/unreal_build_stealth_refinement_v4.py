"""Refine Aura's illustrated face, layered hair and original tattoo linework.

Author new local assets, retaining the original face/DNA and previous studies.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.unreal_build_stealth_refinement_v3 import SculptedLocks, hair_geometry as previous_hair, hair_material
from tools.unreal_build_stealth_face_hair import save_hair
from tools.unreal_build_stealth_face_tattoos import layered_material, SOURCE_FACE
from tools.stealth_tattoo_art import shader as tattoo_shader, svg as tattoo_svg

DEST = '/Game/Aura/Appearance'
FACE = f'{DEST}/SK_StealthFace_V4'
HAIR = f'{DEST}/SM_StealthHair_V4'
FACE_SKIN = f'{DEST}/M_StealthSkin_V5'
BODY_SKIN = f'{DEST}/M_StrikerTattooSkin_V3'


class LayeredLocks(SculptedLocks):
    def bezier_lock(self, controls, width, material=1):
        # Remove the previous cluster of five parallel thin forehead strips.
        # Broad, overlapping clumps give the fringe a less comb-like surface.
        if width < 1.2:
            return
        if controls[-1][1] > 8 and controls[-1][2] > 160:
            width *= 1.12
        super().bezier_lock(controls, width, material)


def hair_geometry(geometry_class=LayeredLocks):
    geo = previous_hair(geometry_class)
    # Irregular broken arcs continue the crown into the temple silhouette.
    for points, width, material in [
        ([(-.5,1,174.1),(-5,4,176.2),(-10,8,171),(-12.3,6.8,167.6)],3.5,2),
        ([(1,-.8,174.3),(-3.1,1.5,176.8),(-7.5,2.5,174),(-10.2,1,172.6)],3.1,2),
        ([(3.8,1.1,173),(6.9,.3,174.6),(10.9,1.7,171.3),(13.1,.8,170.4)],3.6,2),
        ([(5.7,-.8,171),(8.9,-1.3,172.6),(11.6,1,168.7),(13.8,-.5,169.6)],3.2,2),
    ]:
        geo.bezier_lock(points, width, material)
    # Unequal broad violet layers fill the space beside the ears and cheek.
    for side in (-1,1):
        for j in range(4):
            geo.bezier_lock([
                (side*(6.9+j*.45),4.3-j*.9,168.2-j*1.8),
                (side*(9.8+j*.3),7.7-j*.7,167-j*2.2),
                (side*(10.5+j*.4),8.3-j*.9,159.7-j*1.4),
                (side*(12.6+.6*math.sin(j*2.3)),5.6-j*.9,161.6-j*1.7)],
                3.45+.35*math.cos(j*2.2),1 if j else 2)
    return geo


FACE_SHADER = '''
struct FaceInk {
    float segment(float2 p,float2 a,float2 b,float r0,float r1) {
        float2 v=b-a;
        float t=saturate(dot(p-a,v)/max(dot(v,v),1e-8));
        return length(p-a-v*t)-lerp(r0,r1,t);
    }
};
FaceInk ink;
float x=abs(P.x);
float front=smoothstep(7.5,9,P.y);
float face=smoothstep(149,152,P.z)*smoothstep(4,8,P.y);
float lips=exp(-pow(abs(P.x/3.5),4)-pow(abs((P.z-155.4)/.95),4));
float eyes=exp(-pow(abs((x-3.2)/1.9),4)-pow(abs((P.z-162.4)/1.15),4));
float browRegion=exp(-pow(abs((x-3.3)/2.4),4)-pow(abs((P.z-165.1)/.85),4));
float nose=exp(-pow(abs(P.x/1.7),4)-pow(abs((P.z-159.3)/1.8),4));
float3 skin=float3(.3465,.168,.12);
float3 color=lerp(BaseColor,skin,.62*face*(1-max(lips,eyes)));
// Remove the baked brow noise beneath the new skin-bound graphic brow.
color=lerp(color,skin,browRegion*front*.96);
color=lerp(color,skin,nose*front*.20);
color=lerp(color,float3(.31,.132,.115),lips*front*.18);
float2 q=float2(x,P.z);
float aa=max(.5*(fwidth(q.x)+fwidth(q.y)),.012);
float brow=10;
brow=min(brow,ink.segment(q,float2(1.55,164.12),float2(2.5,164.53),.085,.16));
brow=min(brow,ink.segment(q,float2(2.5,164.53),float2(3.6,164.66),.16,.14));
brow=min(brow,ink.segment(q,float2(3.6,164.66),float2(5.02,164.22),.14,.012));
color=lerp(color,float3(.021,.014,.028),(1-smoothstep(-aa,aa,brow))*front*.94);
float liner=10;
// Keep added ink outside the folding lid; the preserved lashes define its edge.
liner=min(liner,ink.segment(q,float2(4.15,162.55),float2(4.55,162.72),.035,.065));
liner=min(liner,ink.segment(q,float2(4.55,162.72),float2(5.20,163.12),.065,.008));
color=lerp(color,float3(.014,.008,.025),(1-smoothstep(-aa,aa,liner))*front*.94);
return color;
'''


def main():
    for path in (FACE,HAIR,FACE_SKIN,BODY_SKIN):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing asset: '+path)
    face = u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE, FACE)
    if face is None or not u.AuraAppearanceTools.add_stealth_face_morph(face,4):
        raise RuntimeError('Could not author protected V4 face shape')
    if not u.EditorAssetLibrary.save_loaded_asset(face):
        raise RuntimeError('Could not save face')
    source = u.load_asset(SOURCE_FACE)
    dm, result = u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(source,u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    _, valid, head = u.GeometryScript_BoneWeights.get_bone_info(dm,'head')
    if not valid:
        raise RuntimeError('Head socket frame unavailable')
    mats = [hair_material('StealthCrown_V5',(.014,.009,.027),.95),
            hair_material('StealthVioletLocks_V5',(.30,.029,.55),.45),
            hair_material('StealthDarkLocks_V5',(.115,.017,.22),.69)]
    geometry = save_hair(hair_geometry(),head.world_transform,mats,HAIR)
    layered_material(f'{DEST}/M_StealthSkin_V2',FACE_SKIN,FACE_SHADER,
                     'Aura graphic brows and face definition',face_skin=True)
    layered_material('/Game/Aura/Wardrobe/StealthStriker/M_StrikerSkinV6',BODY_SKIN,
                     tattoo_shader(3),'Aura layered original ink')
    (ROOT/'aura/assets/appearance/stealth-tattoo-v3.svg').write_text(tattoo_svg(3),encoding='utf-8')
    report = dict(face=FACE,hair=HAIR,face_skin=FACE_SKIN,body_skin=BODY_SKIN,geometry=geometry,
        reference_art='aura/assets/approved-direction.png',
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        tattoo_source_sha256=hashlib.sha256((ROOT/'tools/stealth_tattoo_art.py').read_bytes()).hexdigest(),
        provenance='Original procedural hair, brows and vector ink; copied face/DNA and textures remain Epic-derived local assets.',
        limits='Intermediate interpretation. Protected eye/neck regions, original expression rig and prior V3 blink behavior retained. No independent hair physics.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V4.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_REFINEMENT_V4_BUILT: '+json.dumps(report))


if __name__ == '__main__':
    main()
