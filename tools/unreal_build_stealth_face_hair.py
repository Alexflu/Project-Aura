"""Author local Stealth Striker face/hair in UE Editor Python + GeometryScripting.

The solid swept locks are original procedural geometry. The duplicated face and
its DNA remain Epic content. This keeps the existing expression rig and topology.
"""
import hashlib
import json
import math
import os
from pathlib import Path

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
DEST = '/Game/Aura/Appearance'
SOURCE_FACE = '/Game/MetaHumans/AuraPrototype_Ada/Face/SKM_AuraPrototype_Ada_FaceMesh'
FACE = f'{DEST}/SK_StealthFace_V1'
HAIR_VERSION = os.environ.get('AURA_HAIR_VERSION', 'V1')
if HAIR_VERSION not in ('V1', 'V2'):
    raise ValueError('Use a named local hair study version')
HAIR = f'{DEST}/SM_StealthHair_{HAIR_VERSION}'


def vec(p):
    return u.Vector(*p)


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def mul(a, s):
    return tuple(x*s for x in a)


def unit(p):
    length = math.sqrt(sum(x*x for x in p))
    return mul(p, 1/max(length, 1e-9))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def hair_material(name, tip, purple_start):
    path = f'{DEST}/M_{name}'
    if u.EditorAssetLibrary.does_asset_exist(path):
        return u.load_asset(path)
    mat = u.AssetToolsHelpers.get_asset_tools().create_asset('M_'+name, DEST, u.Material, u.MaterialFactoryNew())
    lib = u.MaterialEditingLibrary

    def node(cls):
        return lib.create_material_expression(mat, cls)

    def constant(value):
        result = node(u.MaterialExpressionConstant)
        result.r = value
        return result

    def color(value):
        result = node(u.MaterialExpressionConstant3Vector)
        result.constant = u.LinearColor(*value, 1)
        return result

    def link(a, output, b, input):
        if not lib.connect_material_expressions(a, output, b, input):
            raise RuntimeError(f'Invalid hair shader link: {b.get_class().get_name()}.{input}')

    uv = node(u.MaterialExpressionTextureCoordinate)
    v = node(u.MaterialExpressionComponentMask)
    v.set_editor_property('r', False)
    v.set_editor_property('g', True)
    link(uv, '', v, '')
    offset = node(u.MaterialExpressionSubtract)
    link(v, '', offset, 'A'); link(constant(purple_start), '', offset, 'B')
    scale = node(u.MaterialExpressionMultiply)
    link(offset, '', scale, 'A'); link(constant(1/(1-purple_start)), '', scale, 'B')
    mask = node(u.MaterialExpressionSaturate)
    link(scale, '', mask, '')
    blend = node(u.MaterialExpressionLinearInterpolate)
    link(color((.006, .004, .012)), '', blend, 'A')
    link(color(tip), '', blend, 'B'); link(mask, '', blend, 'Alpha')
    lib.connect_material_property(blend, '', u.MaterialProperty.MP_BASE_COLOR)
    lib.connect_material_property(constant(.58), '', u.MaterialProperty.MP_ROUGHNESS)
    lib.connect_material_property(constant(.18), '', u.MaterialProperty.MP_SPECULAR)
    mat.set_editor_property('two_sided', True)
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):
        raise RuntimeError(f'Could not save {path}')
    return mat


class HairGeometry:
    def __init__(self):
        self.parts = {}
        self.locks = 0

    def append(self, points, triangles, uvs, material):
        p, t, uv = self.parts.setdefault(material, ([], [], []))
        start = len(p)
        p.extend(points); uv.extend(uvs)
        t.extend(tuple(start+i for i in tri) for tri in triangles)

    def lock(self, path, width, material=1, thickness=.22):
        points, triangles, uv = [], [], []
        sections = 8
        for row, center in enumerate(path):
            t = row/(len(path)-1)
            tangent = unit(sub(path[min(row+1, len(path)-1)], path[max(0, row-1)]))
            normal = unit((center[0]/64, (center[1]-1.8)/90, (center[2]-162.4)/144))
            across = unit(cross(tangent, normal))
            normal = unit(cross(across, tangent))
            # Broad overlapping root, sculpted central ridge, pointed tip.
            radius = width*.5 * max(.015, (1-t)**.55) * (.82+.28*math.sin(math.pi*t))
            for j in range(sections):
                angle = 2*math.pi*j/sections
                point = add(center, add(mul(across, radius*math.cos(angle)),
                                        mul(normal, radius*thickness*math.sin(angle))))
                points.append(point); uv.append((j/sections, t))
            if row:
                for j in range(sections):
                    a = (row-1)*sections+j; b = (row-1)*sections+(j+1)%sections
                    c = row*sections+j; d = row*sections+(j+1)%sections
                    triangles.extend(((a, c, b), (b, c, d)))
        self.append(points, triangles, uv, material)
        self.locks += 1

    def bezier_lock(self, controls, width, material=1):
        path = []
        for i in range(17):
            t = i/16
            weights = ((1-t)**3, 3*(1-t)**2*t, 3*(1-t)*t*t, t**3)
            path.append(tuple(sum(p[k]*w for p, w in zip(controls, weights)) for k in range(3)))
        self.lock(path, width, material)


def scalp(theta, phi, lift=0):
    return ((8.5+lift)*math.sin(theta)*math.sin(phi),
            1.8+(10+lift)*math.sin(theta)*math.cos(phi),
            162.4+(12.2+lift)*math.cos(theta))


def build_hair(head_transform, materials):
    geo = HairGeometry()
    # Solid crown foundation: open face, lower rear hairline, no dithering.
    points, triangles, uv = [], [], []
    rows, columns = 18, 64
    for row in range(rows):
        for j in range(columns):
            phi = j*2*math.pi/columns
            front = max(0, math.cos(phi))
            end = 2.15-(1.12 if HAIR_VERSION == 'V2' else .95)*front**2
            theta = .015 + row/(rows-1)*(end-.015)
            points.append(scalp(theta, phi)); uv.append((j/columns, .25*row/(rows-1)))
            if row:
                a = (row-1)*columns+j; b = (row-1)*columns+(j+1)%columns
                c = row*columns+j; d = row*columns+(j+1)%columns
                triangles.extend(((a, b, c), (b, d, c)))
    geo.append(points, triangles, uv, 0)

    # Staggered rear/side layers. Tips flick outward rather than forming a bob.
    for layer in range(3):
        for j in range(17):
            phi = math.radians(66+j*228/16)
            start = .42+layer*.26
            end = 1.62+layer*.27+.08*math.sin(j*2.7)
            if HAIR_VERSION == 'V2':
                end += .12*math.sin(j*1.9+layer*.8)
            path = []
            for i in range(17):
                t = i/16
                theta = start+(end-start)*t
                angle = phi+.20*math.sin(math.pi*t)+.08*math.sin(j)
                lift = .45+layer*.10+1.9*t**7
                if HAIR_VERSION == 'V2':
                    lift += .45*math.sin(math.pi*t)+(.5+.45*math.sin(j*2.3))*t**6
                p = scalp(theta, angle, lift)
                p = (p[0], p[1], p[2]+1.8*t**7)
                path.append(p)
            width = 3.6-layer*.25
            if HAIR_VERSION == 'V2':
                width = 4.25-layer*.2+.4*math.sin(j*1.6)
            geo.lock(path, width, 1 if layer else 2)

    # Deliberate asymmetry: broad fringe swept diagonally across one brow.
    fringe = [
        ([(-4,5,172),(-1,10,173),(4.8,12.9,168),(5.6,12.1,160.8)],3.8,1),
        ([(-5.5,4.8,171),(-3.5,10.6,173),(2.2,13,168),(3.6,12.4,162.5)],3.4,2),
        ([(-2,4,173.7),(1.2,9.7,174),(6.8,12.7,169),(8.6,10.8,163.2)],3.2,1),
        ([(0,3,174),(4.2,8.7,173.8),(8.6,11.3,169),(10.4,9.8,166)],3.0,2),
        ([(-6,3.8,170),(-8,8.5,171),(-8.8,10.8,167),(-10.3,8.8,165.9)],2.7,2),
        ([(-6.8,3.1,168),(-8.9,7,168),(-8.7,8.6,160),(-10.6,7.6,158.3)],3.0,1),
        ([(6.8,3.5,168),(9,7.2,167),(8.7,8.5,158),(10.7,7.8,156.5)],3.0,1),
        ([(-7.5,1.8,166),(-9.4,4,165),(-8.4,5.1,156),(-9.8,5.2,154)],2.7,1),
        ([(7.5,1.8,166),(9.4,4,165),(8.4,5.1,156),(10,5.5,154)],2.7,1),
    ]
    for controls, width, mat in fringe:
        geo.bezier_lock(controls, width, mat)
    for j in range(3):
        geo.bezier_lock([(-4+j,7,172.3),(-3+j,12,170.5),
                        (j,13.4,167),(1+j,12.8,163.8-j*.6)],1.5,2)
    for side in (-1, 1):
        for j in range(5):
            geo.bezier_lock([(side*5,2,172-j*.9), (side*8,4,171-j*1.3),
                            (side*9,4,166-j*1.8), (side*(12+.25*math.sin(j)),3,167-j*2.1)],
                           3.1, 1 if j else 2)
    for j in range(4 if HAIR_VERSION == 'V1' else 0):
        geo.bezier_lock([(-4+j*.6,-1+j*.6,172.8),(-2+j*.6,0,177),
                        (4+j*.5,-1,177-j*.3),(8+j*.65,-2.5,175-j*.2)],2.8,2)

    if HAIR_VERSION == 'V2':
        # Overlapping, irregular clumps break up the exposed smooth cap. The
        # off-centre part and deeper fringe follow the short-spiky reference.
        for j in range(8):
            f = j/7
            geo.bezier_lock([(-6.8+f*5, 3.8-f*3, 171.8+f*2.8),
                            (-5+f*6, 9.9-f, 175.8+math.sin(j)*.5),
                            (-3+f*10, 13.7-f*.8, 169.8+f),
                            (-1.8+f*11, 12.3-f*1.6, 162+f*4.7+.6*math.sin(j*2))],
                           3.0+.6*math.sin(j*1.8), 1 if j%3 == 0 else 2)
        for j in range(7):
            geo.bezier_lock([(-6.5+j*.35, -1+j*.5, 173),
                            (-8.8+j*.65, 4, 175.5),
                            (-10.4+j*.3, 8.5, 168-j*.35),
                            (-12.3+j*.45, 7.8, 163-j*.85)],
                           3.1, 1 if j%2 else 2)
        for j in range(4):
            geo.bezier_lock([(-4+j*.65,-2.2,173.9),
                            (-4+j*.9,-3,176.5+.4*math.sin(j)),
                            (3+j*.9,-4,176.1+.4*math.cos(j)),
                            (8+j*.75,-5.2,173.6+math.sin(j*1.7))],
                           4.2+.4*math.sin(j), 2)

    return save_hair(geo, head_transform, materials, HAIR)


def save_hair(geo, head_transform, materials, path):
    """Save original lock geometry in the existing head socket's full frame."""
    if u.EditorAssetLibrary.does_asset_exist(path):
        raise RuntimeError('Preserving existing hair: '+path)
    dm = u.DynamicMesh()
    for mid, (positions, indices, uvs) in geo.parts.items():
        buf = u.GeometryScriptSimpleMeshBuffers()
        # Attachment uses the existing head socket, so preserve its full frame.
        buf.vertices = [head_transform.inverse_transform_location(vec(p)) for p in positions]
        buf.triangles = [u.IntVector(*t) for t in indices]
        buf.uv0 = [u.Vector2D(*p) for p in uvs]
        u.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, buf, mid, True)
    u.GeometryScript_Normals.set_per_vertex_normals(dm)
    options = u.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_recompute_normals = False
    options.enable_recompute_tangents = True
    options.enable_collision = False
    mesh, result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, options)
    if mesh is None or result != u.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError('Could not save fitted solid hair')
    mesh.set_editor_property('static_materials', [u.StaticMaterial(material_interface=m, material_slot_name=f'Hair{i}') for i,m in enumerate(materials)])
    if not u.EditorAssetLibrary.save_loaded_asset(mesh):
        raise RuntimeError('Could not save hair materials')
    return {'locks': geo.locks, 'vertices': sum(len(p[0]) for p in geo.parts.values())}


def prepare_eyes():
    # Baked iris colors bypass the procedural color controls. Keep Epic's eye
    # shader and gaze geometry, with separate local instances using those controls.
    lib = u.MaterialEditingLibrary
    for side in ('L', 'R'):
        path = f'{DEST}/MI_StealthEye_{side}_V1'
        if u.EditorAssetLibrary.does_asset_exist(path):
            continue
        source = f'/Game/MetaHumans/AuraPrototype_Ada/Face/Materials/MI_Eye{side}_Baked'
        mat = u.EditorAssetLibrary.duplicate_asset(source, path)
        if mat is None:
            raise RuntimeError('Could not create local eye material')
        for name in ('Use Baked Material', 'Use Custom Iris'):
            if name not in [str(p) for p in lib.get_static_switch_parameter_names(mat)]:
                raise RuntimeError(f'Missing eye shader switch: {name}')
            # UE 5.6's setter returns false even after a successful update.
            # Verify the resulting value instead of relying on that return.
            lib.set_material_instance_static_switch_parameter_value(mat, name, False)
            if lib.get_material_instance_static_switch_parameter_value(mat, name):
                raise RuntimeError(f'Eye shader switch did not update: {name}')
        for name, value in [('Iris Primary Color Hue', .73), ('Iris Secondary Color Hue', .79),
                            ('Iris Primary Color Value', .65), ('Iris Secondary Color Value', .4),
                            ('Iris Global Saturation', 1.15)]:
            lib.set_material_instance_scalar_parameter_value(mat, name, value)
        lib.update_material_instance(mat)
        if not u.EditorAssetLibrary.save_loaded_asset(mat):
            raise RuntimeError('Could not save local eye material')


def prepare_skin():
    """Simplified local skin shader; keep baked features, remove neck undershirt.

    Rest-space masking follows the animated head and never depends on its world
    height. Original textures and the expression/DNA asset are left intact.
    """
    path=f'{DEST}/M_StealthSkin_V2'
    if u.EditorAssetLibrary.does_asset_exist(path):
        return
    lib=u.MaterialEditingLibrary
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_StealthSkin_V2',DEST,u.Material,u.MaterialFactoryNew())
    lib.set_material_usage(mat,u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    lib.set_material_usage(mat,u.MaterialUsage.MATUSAGE_MORPH_TARGETS)
    def node(cls):return lib.create_material_expression(mat,cls)
    def scalar(value):
        result=node(u.MaterialExpressionConstant);result.r=value;return result
    def link(a,out,b,inp):
        if not lib.connect_material_expressions(a,out,b,inp):
            raise RuntimeError(f'Invalid skin shader connection: {b.get_class().get_name()}.{inp}')
    tex=node(u.MaterialExpressionTextureSample)
    tex.texture=u.load_asset('/Game/MetaHumans/AuraPrototype_Ada/Face/Baked/T_Head_BC')
    skin=node(u.MaterialExpressionConstant3Vector);skin.constant=u.LinearColor(.105,.04,.025,1)
    position=node(u.MaterialExpressionPreSkinnedPosition)
    z=node(u.MaterialExpressionComponentMask)
    for channel,value in (('r',False),('g',False),('b',True)):
        z.set_editor_property(channel,value)
    link(position,'',z,'')
    # Rest position is a vertex-stage value. Interpolate only its height into
    # the pixel shader instead of reading PreSkinnedPosition there directly.
    height=node(u.MaterialExpressionVertexInterpolator);link(z,'',height,'VS')
    below=node(u.MaterialExpressionSubtract);link(scalar(149),'',below,'A');link(height,'',below,'B')
    fade=node(u.MaterialExpressionMultiply);link(below,'',fade,'A');link(scalar(.5),'',fade,'B')
    neck=node(u.MaterialExpressionSaturate);link(fade,'',neck,'')
    clean=node(u.MaterialExpressionLinearInterpolate)
    link(tex,'RGB',clean,'A');link(skin,'',clean,'B');link(neck,'',clean,'Alpha')
    soften=node(u.MaterialExpressionLinearInterpolate)
    link(clean,'',soften,'A');link(skin,'',soften,'B');link(scalar(.12),'',soften,'Alpha')
    tint=node(u.MaterialExpressionVectorParameter)
    tint.set_editor_property('parameter_name','Basecolor Global Multiply Post-Bake')
    tint.set_editor_property('default_value',u.LinearColor(3.3,4.2,4.8,1))
    colored=node(u.MaterialExpressionMultiply);link(soften,'',colored,'A');link(tint,'',colored,'B')
    lib.connect_material_property(colored,'',u.MaterialProperty.MP_BASE_COLOR)
    lib.connect_material_property(scalar(.68),'',u.MaterialProperty.MP_ROUGHNESS)
    lib.connect_material_property(scalar(.25),'',u.MaterialProperty.MP_SPECULAR)
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):
        raise RuntimeError('Could not save local skin material')


def main():
    if u.EditorAssetLibrary.does_asset_exist(HAIR):
        raise RuntimeError('Preserving existing hair study. Choose a new path for an iteration.')
    source = u.load_asset(SOURCE_FACE)
    if source is None:
        raise RuntimeError('Assemble the existing Aura MetaHuman first')
    face = u.load_asset(FACE)
    if face is None:
        face = u.EditorAssetLibrary.duplicate_asset(SOURCE_FACE, FACE)
        if not u.AuraAppearanceTools.add_stealth_face_morph(face):
            raise RuntimeError('Could not add the reversible facial shape')
        if not u.EditorAssetLibrary.save_loaded_asset(face):
            raise RuntimeError('Could not save the separate face')
    dm, result = u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(source, u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
    _, valid, head = u.GeometryScript_BoneWeights.get_bone_info(dm, 'head')
    if not valid:
        raise RuntimeError('Matching head attachment unavailable')
    materials = ([hair_material('StealthCrown_V3',(.012,.008,.025),.95),
                  hair_material('StealthVioletLocks_V3',(.33,.035,.58),.36),
                  hair_material('StealthDarkLocks_V3',(.15,.025,.29),.56)]
                 if HAIR_VERSION == 'V2' else
                 [hair_material('StealthCrown_V2',(.012,.008,.025),.95),
                  hair_material('StealthVioletLocks_V2',(.4,.018,.65),.53),
                  hair_material('StealthDarkLocks_V2',(.065,.016,.12),.7)])
    if HAIR_VERSION == 'V2':
        prepare_skin()
    geometry = build_hair(head.world_transform, materials)
    prepare_eyes()
    # Same tint parameter as the face, default neutral, preserving source texture.
    if HAIR_VERSION == 'V1':
        from tools.unreal_build_stealth_striker import exposed_skin
        exposed_skin()
    report = dict(face=FACE, hair=HAIR, source_face=SOURCE_FACE, geometry=geometry,
                  reference_art='aura/assets/approved-direction.png',
                  source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  provenance='Original procedural hair; face/DNA remain Epic-derived local assets.',
                  limits='Intermediate stylized study; facial expression and live rendering checks required. Hair follows head, no secondary physics.')
    if HAIR_VERSION == 'V2':
        report['skin_material']=f'{DEST}/M_StealthSkin_V2'
        report['limits']='Intermediate stylized study. Expression geometry and DNA preserved; simplified skin omits animated wrinkle maps and micro-normal detail. Hair follows the head without secondary physics.'
    destination = ROOT/f'unreal/AuraBody/Saved/Aura/stealth-face-hair-{HAIR_VERSION}.json'
    destination.write_text(json.dumps(report, indent=2))
    u.log('AURA_FACE_HAIR_BUILT: '+json.dumps(report))


if __name__ == '__main__':
    import sys
    sys.path.insert(0, str(ROOT))
    main()
