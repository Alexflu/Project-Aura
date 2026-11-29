"""Author a softer face, curved purple clumps and flowing skin-bound ink.

Face V6, Hair V9, Skin V9 and Tattoo V7 preserve the previous local studies.
The hair keeps the scalp section and root-to-tip UV convention used by dynamics.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.unreal_build_stealth_refinement_v7 import lifted_hair
from tools.unreal_build_stealth_refinement_v6 import SweptLocks
from tools.unreal_build_stealth_refinement_v4 import FACE_SHADER
from tools.unreal_build_stealth_refinement_v3 import hair_material
from tools.unreal_build_stealth_face_hair import add, sub, mul, unit, cross, save_hair
from tools.unreal_build_stealth_face_tattoos import layered_material, SOURCE_FACE
from tools.stealth_tattoo_art import shader as tattoo_shader, svg as tattoo_svg

DEST = '/Game/Aura/Appearance'
FACE = f'{DEST}/SK_StealthFace_V6'
HAIR = f'{DEST}/SM_StealthHair_V9'
FACE_SKIN = f'{DEST}/M_StealthSkin_V9'
BODY_SKIN = f'{DEST}/M_StrikerTattooSkin_V7'


class CurvedLocks(SweptLocks):
    def lock(self, path, width, material=1, thickness=.34):
        points, triangles, uv = [], [], []
        sections = 10
        seed = path[-1][0]*.71+path[0][2]*.19+path[-1][2]*.43
        crown = path[0][2]>171 and path[-1][2]>167 and min(p[1] for p in path)<5
        side = abs(path[-1][0])>9 and path[-1][2]<170
        fringe = path[-1][0]<0 and path[-1][1]>8 and path[0][2]>171
        open_temple = path[-1][0]>8 and path[-1][2]<164
        shaped = []
        for row, center in enumerate(path):
            t = row/(len(path)-1)
            x,y,z = center
            # Keep the fitted root and all UVs. Unequal final bends turn the
            # comb-like fringe into broader overlapping, curved clumps.
            bend = max(0, (t-.28)/.72)
            if side:
                x += math.copysign(1,x)*.85*math.sin(seed*1.7)*t**3
                y += .8*math.cos(seed*2.3)*t**3
                z += (1.05*math.sin(seed*2.1)-.35)*t**3
            if crown:
                z -= max(0,z-173.5)*.32
            if fringe:
                x -= (.7+.45*math.sin(seed))*math.sin(math.pi*bend)
                x -= (.35+.3*math.cos(seed))*bend**3
                z += (.55+.65*math.sin(seed*1.3))*bend**3
                if path[-1][0]>-3.5:
                    z += 1.1*bend**3
            if open_temple:
                z += min(2.4, 1.4+(164-path[-1][2])*.12)*bend**3
                x += .8*bend**4
                y -= .65*bend**3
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
            radius = width*.5*max(.009,(1-t)**.62)*(.84+.38*math.sin(math.pi*t))
            radius *= (1.16 if crown else 1)*(.94+.10*math.cos(seed))
            if fringe:
                radius *= 1+.18*math.sin(math.pi*t)**2
            depth = .28 if crown else .24 if fringe else .29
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


def face_shader():
    code = FACE_SHADER.replace('.62*face','.82*face').replace('nose*front*.20','nose*front*.58')
    code = code.replace('lips*front*.18','lips*front*.66')
    code = code.replace('float3(.31,.132,.115)','float3(.33,.154,.127)')
    # The low-contrast lip color follows the original mouth's rest-space mask,
    # including inner surfaces, so speech does not reveal a painted-on mouth.
    code = code.replace('float2(2.5,164.53)','float2(2.5,164.58)')
    code = code.replace('float2(3.6,164.66)','float2(3.6,164.79)')
    code = code.replace('float2(5.02,164.22)','float2(5.02,164.39)')
    return code.replace('float2(5.20,163.12),.065,.008','float2(5.36,163.18),.070,.008')


def main():
    for path in (FACE,HAIR,FACE_SKIN,BODY_SKIN):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing asset: '+path)
    face = u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE,FACE)
    if face is None or not u.AuraAppearanceTools.add_stealth_face_morph(face,6):
        raise RuntimeError('Could not author protected V6 face shape')
    if not u.EditorAssetLibrary.save_loaded_asset(face):
        raise RuntimeError('Could not save face')
    source = u.load_asset(SOURCE_FACE)
    dm,result = u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(source,u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    _,valid,head = u.GeometryScript_BoneWeights.get_bone_info(dm,'head')
    if not valid:
        raise RuntimeError('Matching head socket unavailable')
    mats = [hair_material('StealthCrown_V9',(.014,.009,.027),.95),
            hair_material('StealthVioletLocks_V9',(.36,.038,.64),.42),
            hair_material('StealthDarkLocks_V9',(.17,.023,.32),.54)]
    geometry = save_hair(lifted_hair(CurvedLocks),head.world_transform,mats,HAIR)
    hair = u.load_asset(HAIR)
    hair.set_editor_property('allow_cpu_access',True)
    if not u.EditorAssetLibrary.save_loaded_asset(hair):
        raise RuntimeError('Could not save hair dynamics data')
    layered_material(f'{DEST}/M_StealthSkin_V2',FACE_SKIN,face_shader(),
                     'Aura softer mouth planes and angled brows',face_skin=True)
    layered_material('/Game/Aura/Wardrobe/StealthStriker/M_StrikerSkinV6',BODY_SKIN,
                     tattoo_shader(7),'Aura flowing shoulder curls and curved waist crest')
    (ROOT/'aura/assets/appearance/stealth-tattoo-v7.svg').write_text(tattoo_svg(7),encoding='utf-8')
    report = dict(face=FACE,hair=HAIR,face_skin=FACE_SKIN,body_skin=BODY_SKIN,geometry=geometry,
        eyes='V3',allow_cpu_access=True,reference_art='aura/assets/approved-direction.png',
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        tattoo_source_sha256=hashlib.sha256((ROOT/'tools/stealth_tattoo_art.py').read_bytes()).hexdigest(),
        provenance='Original procedural hair and ink; inherited Epic face/DNA/textures stay local.',
        limits='Intermediate likeness. Eye/neck protected; reference skeleton and expression rig preserved. Bounded hair-tip motion, not strand collision.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V8.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_REFINEMENT_V8_BUILT: '+json.dumps(report))


if __name__ == '__main__':
    main()
