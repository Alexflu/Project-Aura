"""Author a compact face, irregular violet locks and finer skin-bound ink.

New local assets keep every previous study and the original expression rig.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.unreal_build_stealth_refinement_v4 import LayeredLocks, hair_geometry, FACE_SHADER
from tools.unreal_build_stealth_face_hair import add, sub, mul, unit, cross, save_hair
from tools.unreal_build_stealth_refinement_v3 import hair_material
from tools.unreal_build_stealth_face_tattoos import layered_material, SOURCE_FACE
from tools.stealth_tattoo_art import shader as tattoo_shader, svg as tattoo_svg

DEST = '/Game/Aura/Appearance'
FACE = f'{DEST}/SK_StealthFace_V5'
HAIR = f'{DEST}/SM_StealthHair_V6'
FACE_SKIN = f'{DEST}/M_StealthSkin_V7'
BODY_SKIN = f'{DEST}/M_StrikerTattooSkin_V5'


class SweptLocks(LayeredLocks):
    def lock(self, path, width, material=1, thickness=.34):
        points, triangles, uv = [], [], []
        sections = 10
        seed = path[-1][0]*.71+path[0][2]*.19+path[-1][2]*.43
        crown = path[0][2]>171 and path[-1][2]>167 and min(p[1] for p in path)<5
        side = abs(path[-1][0])>9 and path[-1][2]<170
        shaped = []
        for row, center in enumerate(path):
            t = row/(len(path)-1)
            x,y,z = center
            # Break the stacked comb pattern with unequal outward/downward
            # tips. The fitted roots and the main diagonal fringe stay put.
            if side:
                x += math.copysign(1,x)*.85*math.sin(seed*1.7)*t**3
                y += .8*math.cos(seed*2.3)*t**3
                z += (1.05*math.sin(seed*2.1)-.35)*t**3
            if crown:
                z -= max(0,z-173.5)*.32
            shaped.append((x,y,z))
        for row, center in enumerate(shaped):
            t = row/(len(shaped)-1)
            tangent = unit(sub(shaped[min(row+1,len(shaped)-1)],shaped[max(0,row-1)]))
            normal = unit((center[0]/64,(center[1]-1.8)/90,(center[2]-162.4)/144))
            across = unit(cross(tangent,normal))
            normal = unit(cross(across,tangent))
            roll = (.35 if crown else .16+.19*math.sin(seed))*math.sin(math.pi*t)
            wide = add(mul(across,math.cos(roll)),mul(normal,math.sin(roll)))
            deep = add(mul(normal,math.cos(roll)),mul(across,-math.sin(roll)))
            # Broad crown surfaces overlap into a broken silhouette. A sharper
            # taper keeps the violet ends pointed rather than tubular.
            radius = width*.5*max(.009,(1-t)**.62)*(.84+.38*math.sin(math.pi*t))
            radius *= (1.16 if crown else 1)*(.94+.10*math.cos(seed))
            depth = .28 if crown else .34
            for j in range(sections):
                angle = 2*math.pi*j/sections
                points.append(add(center,add(mul(wide,radius*math.cos(angle)),
                                              mul(deep,radius*depth*math.sin(angle)))))
                uv.append((j/sections,t))
            if row:
                for j in range(sections):
                    a=(row-1)*sections+j; b=(row-1)*sections+(j+1)%sections
                    c=row*sections+j; d=row*sections+(j+1)%sections
                    triangles.extend(((a,c,b),(b,c,d)))
        self.append(points,triangles,uv,material)
        self.locks += 1


def main():
    for path in (FACE,HAIR,FACE_SKIN,BODY_SKIN):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing asset: '+path)
    face = u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE,FACE)
    if face is None or not u.AuraAppearanceTools.add_stealth_face_morph(face,5):
        raise RuntimeError('Could not author protected V5 face shape')
    if not u.EditorAssetLibrary.save_loaded_asset(face):
        raise RuntimeError('Could not save face')
    source = u.load_asset(SOURCE_FACE)
    dm,result = u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(source,u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    _,valid,head = u.GeometryScript_BoneWeights.get_bone_info(dm,'head')
    if not valid:
        raise RuntimeError('Matching head socket unavailable')
    mats = [hair_material('StealthCrown_V7',(.014,.009,.027),.95),
            hair_material('StealthVioletLocks_V7',(.34,.032,.60),.48),
            hair_material('StealthDarkLocks_V7',(.12,.019,.24),.70)]
    geometry = save_hair(hair_geometry(SweptLocks),head.world_transform,mats,HAIR)
    code = FACE_SHADER.replace('.62*face','.78*face').replace('nose*front*.20','nose*front*.48')
    code = code.replace('lips*front*.18','lips*front*.40')
    layered_material(f'{DEST}/M_StealthSkin_V2',FACE_SKIN,code,
                     'Aura compact illustrated face with softened lip shading',face_skin=True)
    layered_material('/Game/Aura/Wardrobe/StealthStriker/M_StrikerSkinV6',BODY_SKIN,
                     tattoo_shader(5),'Aura fine curling shoulder contours and waist crest')
    (ROOT/'aura/assets/appearance/stealth-tattoo-v5.svg').write_text(tattoo_svg(5),encoding='utf-8')
    report = dict(face=FACE,hair=HAIR,face_skin=FACE_SKIN,body_skin=BODY_SKIN,
        geometry=geometry,reference_art='aura/assets/approved-direction.png',
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        tattoo_source_sha256=hashlib.sha256((ROOT/'tools/stealth_tattoo_art.py').read_bytes()).hexdigest(),
        provenance='Original procedural hair and ink; inherited Epic face/DNA/textures stay local.',
        limits='Intermediate likeness. Eye sockets, neck and original facial rig preserved. No independent hair physics.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V6.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_REFINEMENT_V6_BUILT: '+json.dumps(report))


if __name__ == '__main__':
    main()
