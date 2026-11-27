"""Author original modular Violet Mantle geometry in Unreal Editor Python.

Run with GeometryScripting enabled. Hinges use the fitted body's reference axes.
Existing assets are preserved; this script only creates the named first study.
"""
import hashlib
import json
import math
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
DEST = '/Game/Aura/Wardrobe/MantleV1'


def material(name, color, glow=(0, 0, 0), unlit=False):
    path = f'{DEST}/M_{name}'
    if u.EditorAssetLibrary.does_asset_exist(path):
        return u.load_asset(path)
    mat = u.AssetToolsHelpers.get_asset_tools().create_asset('M_'+name, DEST, u.Material, u.MaterialFactoryNew())
    mat.set_editor_property('two_sided', True)
    if unlit:
        mat.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
    lib = u.MaterialEditingLibrary
    def rgb(value):
        node = lib.create_material_expression(mat, u.MaterialExpressionConstant3Vector)
        node.constant = u.LinearColor(*value, 1)
        return node
    lib.connect_material_property(rgb(color), '', u.MaterialProperty.MP_BASE_COLOR)
    roughness = lib.create_material_expression(mat, u.MaterialExpressionConstant)
    roughness.r = .48
    lib.connect_material_property(roughness, '', u.MaterialProperty.MP_ROUGHNESS)
    amount = lib.create_material_expression(mat, u.MaterialExpressionScalarParameter)
    amount.set_editor_property('parameter_name', 'TransformGlow')
    amount.set_editor_property('default_value', .16)
    product = lib.create_material_expression(mat, u.MaterialExpressionMultiply)
    lib.connect_material_expressions(rgb(glow), '', product, 'A')
    lib.connect_material_expressions(amount, '', product, 'B')
    lib.connect_material_property(product, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):
        raise RuntimeError('Could not save '+path)
    return mat


class Geometry:
    def __init__(self, pivot):
        self.pivot = pivot
        self.parts = {}

    def quad(self, a, b, c, d, material=0):
        vertices, triangles = self.parts.setdefault(material, ([], []))
        start = len(vertices)
        vertices.extend(tuple(v-p for v, p in zip(point, self.pivot)) for point in (a, b, c, d))
        triangles.extend(((start, start+1, start+2), (start, start+2, start+3)))

    def grid(self, rows, material=0, edge=False):
        for row in range(len(rows)-1):
            for col in range(len(rows[0])-1):
                slot = 2 if edge and col in (0, len(rows[0])-2) else material
                self.quad(rows[row][col], rows[row][col+1], rows[row+1][col+1], rows[row+1][col], slot)

    def plate(self, points, depth=.6):
        # A raised central ridge keeps the shoulder silhouette angular.
        center = tuple(sum(p[i] for p in points)/len(points) for i in range(3))
        ridge = (center[0], center[1], center[2]+depth)
        inner = [tuple(.88*p[i]+.12*center[i] for i in range(3)) for p in points]
        for i in range(len(points)):
            j = (i+1) % len(points)
            self.quad(points[i], points[j], inner[j], inner[i], 2)
            self.quad(inner[i], inner[j], ridge, ridge, 1)
            bottom_i = (points[i][0], points[i][1], points[i][2]-2)
            bottom_j = (points[j][0], points[j][1], points[j][2]-2)
            self.quad(points[i], bottom_i, bottom_j, points[j], 1)

    def save(self, name, materials):
        path = f'{DEST}/{name}'
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing study: '+path)
        mesh = u.DynamicMesh()
        for slot, (vertices, triangles) in sorted(self.parts.items()):
            buffers = u.GeometryScriptSimpleMeshBuffers()
            buffers.vertices = [u.Vector(*p) for p in vertices]
            buffers.triangles = [u.IntVector(*t) for t in triangles]
            buffers.uv0 = [u.Vector2D(*((0,0),(1,0),(1,1),(0,1))[i % 4]) for i in range(len(vertices))]
            u.GeometryScript_MeshEdits.append_buffers_to_mesh(mesh, buffers, slot, True)
        u.GeometryScript_Normals.set_per_vertex_normals(mesh)
        options = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        options.enable_recompute_normals = False
        options.enable_collision = False
        asset, result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh, path, options)
        if asset is None or result != u.GeometryScriptOutcomePins.SUCCESS:
            raise RuntimeError('Could not create '+path)
        asset.set_editor_property('static_materials', [u.StaticMaterial(material_interface=m, material_slot_name=f'Mantle{i}') for i,m in enumerate(materials)])
        if not u.EditorAssetLibrary.save_loaded_asset(asset):
            raise RuntimeError('Could not save '+path)
        return {'asset': path, 'triangles': sum(len(t) for p,t in self.parts.values())}


def arc(radius_x, radius_y, z, start, end, count=18):
    return [(radius_x*math.sin(math.radians(a)), radius_y*math.cos(math.radians(a)), z)
            for a in [start+(end-start)*i/count for i in range(count+1)]]


def main():
    names = ['Back', 'Collar', 'ShoulderL', 'ShoulderR', 'Waist', 'TailL', 'TailR', 'Ribbon']
    for name in names:
        if u.EditorAssetLibrary.does_asset_exist(f'{DEST}/SM_{name}'):
            raise RuntimeError('Existing Mantle study is preserved. Use a new version to iterate.')
    materials = [material('Fabric', (.012,.007,.028)), material('Armor', (.04,.022,.072)),
                 material('VioletEdge', (.24,.015,.5), (.2,.005,.5)),
                 material('Ribbon', (.24,.015,.7), (.24,.015,.7), True)]
    meshes = []
    back = Geometry((0,-8,123))
    back.grid([arc(18,12,134,80,280), arc(17,13,121,80,280), arc(14,12,111,85,275)], edge=True)
    meshes.append(back.save('SM_Back', materials))
    collar = Geometry((0,-4,137))
    collar.grid([arc(6.5,7.5,137,50,310), arc(10,9.8,144,50,310)], 1, edge=True)
    # A bright top lip outlines the open high collar without covering the face.
    collar.grid([arc(9.7,9.5,143.4,50,310), arc(10,9.8,144,50,310)], 2)
    meshes.append(collar.save('SM_Collar', materials))
    for side, name in ((1,'L'),(-1,'R')):
        shoulder = Geometry((side*20,0,132))
        for layer in range(2):
            x, z = 15+layer*6, 141-layer*5
            shoulder.plate([(side*x,10,z), (side*(x+10),9,z-1), (side*(x+14),-2,z-8),
                            (side*(x+9),-12,z-4), (side*x,-10,z)], 4)
        meshes.append(shoulder.save('SM_Shoulder'+name, materials))
    waist = Geometry((0,0,97))
    waist.grid([arc(15,11,100,0,360,36), arc(18,12,94,0,360,36)], 1)
    waist.grid([arc(15.4,11.4,99.7,0,360,36), arc(15.6,11.6,99,0,360,36)], 2)
    meshes.append(waist.save('SM_Waist', materials))
    for side, name in ((1,'L'),(-1,'R')):
        tail = Geometry((side*12,-5,98))
        rows = []
        for row, (radius,z) in enumerate(((18,98),(24,86),(32,57),(38,30))):
            points = []
            for j in range(19):
                t = j/18
                angle = math.radians(58+115*t)
                # Long rear point, rising front edge; split down the back.
                hem = (16*(1-t)+6*math.sin(t*math.pi)) if row == 3 else 0
                points.append((side*radius*math.sin(angle), (radius*.7)*math.cos(angle)-2, z+hem))
            rows.append(points)
        tail.grid(rows, edge=True)
        tail.grid([[(x,y-.1,z+.65) for x,y,z in rows[-1]], rows[-1]], 2)
        meshes.append(tail.save('SM_Tail'+name, materials))
    ribbon = Geometry((0,0,0))
    rows = [[], []]
    for i in range(49):
        t = i/48; angle = math.radians(285*t)
        width = .2+2.2*math.sin(math.pi*t)**.7
        for row, sign in enumerate((-1,1)):
            rows[row].append((39*math.cos(angle), 29*math.sin(angle), 12*(t-.5)+sign*width))
    ribbon.grid(rows, 3)
    meshes.append(ribbon.save('SM_Ribbon', materials))
    report = dict(meshes=meshes, source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  provenance='Original procedural garment panels and energy ribbons. Separate from Epic body assets.',
                  limits='First rigid modular transformation study; no cloth simulation or fluid mesh morphing.')
    (ROOT/'unreal/AuraBody/Saved/Aura/mantle-V1.json').write_text(json.dumps(report, indent=2))
    u.log('AURA_MANTLE_BUILT: '+json.dumps(report))


if __name__ == '__main__':
    main()
