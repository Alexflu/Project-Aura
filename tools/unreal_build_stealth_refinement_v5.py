"""Volume and shading refinement on Aura's existing protected face rig."""
import hashlib
import json
import math
from pathlib import Path
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.unreal_build_stealth_refinement_v4 import LayeredLocks, hair_geometry as layered_hair, FACE_SHADER
from tools.unreal_build_stealth_face_hair import add, sub, mul, unit, cross, save_hair
from tools.unreal_build_stealth_refinement_v3 import hair_material
from tools.unreal_build_stealth_face_tattoos import layered_material, SOURCE_FACE
from tools.stealth_tattoo_art import shader as tattoo_shader, svg as tattoo_svg

DEST = '/Game/Aura/Appearance'
HAIR = f'{DEST}/SM_StealthHair_V5'
FACE_SKIN = f'{DEST}/M_StealthSkin_V6'
BODY_SKIN = f'{DEST}/M_StrikerTattooSkin_V4'


class VolumeLocks(LayeredLocks):
    def lock(self, path, width, material=1, thickness=.34):
        points, triangles, uv = [], [], []
        sections = 10
        seed = path[-1][0]*.71+path[0][2]*.19+path[-1][2]*.43
        crown = path[0][2]>171 and path[-1][2]>167 and min(p[1] for p in path)<5
        for row, center in enumerate(path):
            t = row/(len(path)-1)
            tangent = unit(sub(path[min(row+1,len(path)-1)],path[max(0,row-1)]))
            normal = unit((center[0]/64,(center[1]-1.8)/90,(center[2]-162.4)/144))
            across = unit(cross(tangent,normal))
            normal = unit(cross(across,tangent))
            # Gentle roll exposes the crown clumps' broad faces, and breaks up
            # the uniformly flat temple blades while preserving fitted roots.
            roll = (.65 if crown else .18+.12*math.sin(seed))*math.sin(math.pi*t)
            wide = add(mul(across,math.cos(roll)),mul(normal,math.sin(roll)))
            deep = add(mul(normal,math.cos(roll)),mul(across,-math.sin(roll)))
            center = add(center,mul(normal,.16*math.sin(seed)*math.sin(math.pi*t)))
            radius = width*.5*max(.015,(1-t)**.49)*(.80+.31*math.sin(math.pi*t))
            radius *= .96+.055*math.cos(seed+t*4)
            depth = .51 if crown else .42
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
    for path in (HAIR,FACE_SKIN,BODY_SKIN):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing asset: '+path)
    source=u.load_asset(SOURCE_FACE)
    dm,result=u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(source,u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    _,valid,head=u.GeometryScript_BoneWeights.get_bone_info(dm,'head')
    if not valid:raise RuntimeError('Matching head socket unavailable')
    mats=[hair_material('StealthCrown_V6',(.014,.009,.027),.95),
          hair_material('StealthVioletLocks_V6',(.32,.031,.57),.45),
          hair_material('StealthDarkLocks_V6',(.12,.019,.23),.67)]
    geometry=save_hair(layered_hair(VolumeLocks),head.world_transform,mats,HAIR)
    face_code=FACE_SHADER.replace('.62*face','.76*face').replace('nose*front*.20','nose*front*.38')
    face_code=face_code.replace('lips*front*.18','lips*front*.25')
    layered_material(f'{DEST}/M_StealthSkin_V2',FACE_SKIN,face_code,
                     'Aura softened illustrated face shading',face_skin=True)
    layered_material('/Game/Aura/Wardrobe/StealthStriker/M_StrikerSkinV6',BODY_SKIN,
                     tattoo_shader(4),'Aura refined arm ink and curled waist crest')
    (ROOT/'aura/assets/appearance/stealth-tattoo-v4.svg').write_text(tattoo_svg(4),encoding='utf-8')
    report=dict(face=f'{DEST}/SK_StealthFace_V4',hair=HAIR,face_skin=FACE_SKIN,body_skin=BODY_SKIN,
        geometry=geometry,reference_art='aura/assets/approved-direction.png',
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        tattoo_source_sha256=hashlib.sha256((ROOT/'tools/stealth_tattoo_art.py').read_bytes()).hexdigest(),
        provenance='Original procedural hair and ink; inherited Epic face/DNA/textures stay local.',
        limits='Appearance study; face geometry, rig, gaze, mouth and blink behavior unchanged. No independent hair physics.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-refinement-V5.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_REFINEMENT_V5_BUILT: '+json.dumps(report))


if __name__ == '__main__':main()
