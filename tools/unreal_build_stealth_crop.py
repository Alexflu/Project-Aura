"""Author the real shorter Stealth Striker crop as fitted outfit V9.

Run in UE 5.6 Editor Python after Outfit V8, with GeometryScripting enabled.
This rebuilds the fitted surface from the same recovered body, raising its crop
boundary from z=110.5 to 116 cm. The newly exposed region uses original body UVs,
body positions and skin slot 0; no skin color is painted over clothing.

The V8 details are retained except their old lower crop band and single buckle.
A body-fitted band at z=116..118, two closed leather straps and small buckles
replace them. The new straps are skinned to the fitted body, not independently
simulated; the existing Mantle cloth solver and transformations are untouched.

Sources:
  /Game/Aura/Wardrobe/SK_FittedBodyReference
  /Game/Aura/Wardrobe/StealthStriker/SK_StrikerSurface_V8
  /Game/Aura/Wardrobe/StealthStriker/SK_StrikerDetails_V8
Outputs (existing outputs are never overwritten):
  /Game/Aura/Wardrobe/StealthStriker/SK_StrikerSurface_V9
  /Game/Aura/Wardrobe/StealthStriker/SK_StrikerDetails_V9

All five material slots retain their corresponding V8 assets. Source package
hashes, topology counts, bone hierarchy/rest transforms, skin-weight checks and
the exact changed region are recorded in Saved/Aura/stealth-crop-V9.json.
Source garment morph targets must be empty; this author never discards an
artist-added garment morph. Face/voice assets and all earlier outfits remain.
Generated fitted assets retain their existing Epic licensing restrictions.
"""

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

import unreal as u


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools import unreal_build_stealth_striker as fitted
from tools.stealth_crop_geometry import (
    HEM, BAND_TOP, closed_strip, is_old_hem_triangle, resample_closed,
    strap_path, surface_material,
)

DEST = '/Game/Aura/Wardrobe/StealthStriker'
REFERENCE = '/Game/Aura/Wardrobe/SK_FittedBodyReference'
SOURCES = {part:f'{DEST}/SK_Striker{part}_V8' for part in ('Surface','Details')}
OUTPUTS = {part:f'{DEST}/SK_Striker{part}_V9' for part in SOURCES}
EXPECTED = {
    'Surface': ['M_StrikerSkinV6','M_StrikerPanelFabric_V8','M_StrikerLeather_V8',
                'M_StrikerPanelFabric_V8','M_StrikerBrushedMetal_V8'],
    'Details': ['M_StrikerSkinV6','M_StrikerPanelFabric_V8','M_StrikerLeather_V8',
                'M_StrikerVioletTrim_V8','M_StrikerBrushedMetal_V8'],
}
G = u.GeometryScript_MeshQueries
L = u.GeometryScript_List
E = u.GeometryScript_MeshEdits
M = u.GeometryScript_Materials
B = u.GeometryScript_BoneWeights
N = u.GeometryScript_Normals
REPAIR = u.GeometryScript_MeshRepair


def arrays(mesh):
    points = L.convert_vector_list_to_array(G.get_all_vertex_positions(mesh,False)[1])
    triangles = L.convert_triangle_list_to_array(G.get_all_triangle_indices(mesh,False)[1])
    return points,triangles


def material_ids(mesh):
    _,indices,valid = M.get_all_triangle_material_i_ds(mesh)
    if not valid:
        raise RuntimeError('Expected fitted triangle material IDs')
    return L.convert_index_list_to_array(indices)


def set_material_ids(mesh,ids):
    M.set_all_triangle_material_i_ds(mesh,L.convert_array_to_index_list(ids),True)


def slice_at(mesh,height):
    u.GeometryScript_MeshBooleans.apply_mesh_plane_slice(
        mesh,u.Transform(location=u.Vector(0,0,height)),
        u.GeometryScriptMeshPlaneSliceOptions(fill_holes=False,fill_spans=False,gap_width=0))


def rig_signature(mesh):
    bones = B.get_all_bones_info(mesh)[1]
    records = [(int(b.index),str(b.name),int(b.parent_index),b.local_transform.export_text())
               for b in bones]
    if len(records) < 100 or len({b[1] for b in records}) != len(records):
        raise RuntimeError('Expected the complete fitted body hierarchy')
    return dict(bones=len(records),sha256=hashlib.sha256(
        json.dumps(records,separators=(',',':')).encode()).hexdigest())


def mesh_summary(mesh):
    points,triangles = arrays(mesh)
    ids = material_ids(mesh)
    return dict(vertices=len(points),triangles=len(triangles),
                material_triangles=dict(sorted(Counter(ids).items())),rig=rig_signature(mesh))


def validate_weights(mesh):
    points,_ = arrays(mesh)
    bone_count = rig_signature(mesh)['bones']
    # Check every vertex in the new waist/strap region plus a regular sample of
    # the unchanged extremities. Native motion tests remain a separate check.
    check = set(range(0,len(points),max(1,len(points)//256)))
    check.update(i for i,p in enumerate(points) if 105 <= p.z <= 120)
    for index in sorted(check):
        _,weights,valid = B.get_vertex_bone_weights(mesh,index)
        if not valid or not weights or any(w.bone_index < 0 or w.bone_index >= bone_count
                                           or w.weight < 0 for w in weights):
            raise RuntimeError('Invalid garment bone weights at vertex '+str(index))
        if abs(sum(w.weight for w in weights)-1) > .002:
            raise RuntimeError('Unnormalized garment bone weights at vertex '+str(index))
    return dict(vertices_checked=len(check),waist_region_exhaustive=True,normalized=True)


def package_hash(path):
    relative = path.removeprefix('/Game/')
    source = ROOT/'unreal/AuraBody/Content'/(relative+'.uasset')
    if not source.is_file():
        raise RuntimeError('Expected a saved source package: '+str(source))
    return hashlib.sha256(source.read_bytes()).hexdigest()


def build_surface(reference):
    source = fitted.read_mesh(reference)
    mesh = fitted.read_mesh(reference)
    # Keep the established lower-body clothing boundaries and replace the old
    # crop cut. A zero-gap plane slice duplicates its boundary vertices: keeping
    # the now-exposed 110.5 cm cut gives the two skin sides separate recomputed
    # normals and can leave a seam. The abdomen stays continuous below HEM;
    # baked undershirt colors are handled separately by the body skin shader.
    for height in (32.5,63.8,65.8,68.8,71.5,77.5,96.5,100,HEM):
        slice_at(mesh,height)
    options = u.GeometryScriptMeshPlaneSliceOptions(fill_holes=False,fill_spans=False,gap_width=0)
    for angle in (-45,45):
        u.GeometryScript_MeshBooleans.apply_mesh_plane_slice(
            mesh,u.Transform(location=u.Vector(0,0,147),rotation=u.Rotator(pitch=angle)),options)
    REPAIR.compact_mesh(mesh)
    points,triangles = arrays(mesh)
    normals = L.convert_vector_list_to_array(N.get_mesh_per_vertex_normals(mesh,True)[1])
    if min(p.z for p in points)>1 or max(p.z for p in points)<140:
        raise RuntimeError('Reference is not the complete fitted body')
    ids = []
    remove = []
    exposed = 0
    for index,triangle in enumerate(triangles):
        vertices = [points[i] for i in (triangle.x,triangle.y,triangle.z)]
        x,y,z = [sum(getattr(p,axis) for p in vertices)/3 for axis in ('x','y','z')]
        material = surface_material(x,y,z)
        ids.append(material)
        if z < 32.5:
            remove.append(index)
        if abs(x)<18 and 110.5 < z < HEM and material == 0:
            exposed += 1
    if exposed < 100:
        raise RuntimeError('Shorter crop did not expose enough actual body triangles')
    set_material_ids(mesh,ids)
    displaced = []
    for p,n in zip(points,normals):
        # Exactly the existing clothing clearances; newly exposed skin uses zero.
        offset = (0,.24,.55,.30)[surface_material(p.x,p.y,p.z)]
        displaced.append(u.Vector(p.x+n.x*offset,p.y+n.y*offset,p.z+n.z*offset))
    E.set_all_mesh_vertex_positions(mesh,L.convert_array_to_vector_list(displaced))
    E.delete_triangles_from_mesh(mesh,L.convert_array_to_index_list(remove),True)
    REPAIR.compact_mesh(mesh)
    N.set_per_vertex_normals(mesh)
    # Same nearest-surface interpolation used for the original fitted outfit.
    # Bone proportions and weights come from this exact body, never a preset.
    B.transfer_bone_weights_from_mesh(source,mesh)
    return mesh,dict(newly_exposed_skin_triangles=exposed,old_hem_cm=110.5,new_hem_cm=HEM,
                     obsolete_hem_cut_removed=True)


def build_band(reference):
    band = fitted.read_mesh(reference)
    for height in (HEM,BAND_TOP):
        slice_at(band,height)
    REPAIR.compact_mesh(band)
    points,triangles = arrays(band)
    normals = L.convert_vector_list_to_array(N.get_mesh_per_vertex_normals(band,True)[1])
    remove = []
    keep_vertices = set()
    for index,t in enumerate(triangles):
        indices = (t.x,t.y,t.z)
        x,z = [sum(getattr(points[i],axis) for i in indices)/3 for axis in ('x','z')]
        if not (abs(x)<22 and HEM < z < BAND_TOP):
            remove.append(index)
        else:
            keep_vertices.update(indices)
    # Take the actual lower boundary before moving it out from the body. It is
    # a fitted circumference, not an ellipse that can cut into the abdomen.
    section = {}
    for index in keep_vertices:
        p,n = points[index],normals[index]
        if abs(p.z-HEM)<.005:
            q = (p.x+n.x*.54,p.y+n.y*.54,p.z+n.z*.54+.03)
            section[tuple(round(c,5) for c in q)] = q
    if len(section)<20:
        raise RuntimeError('Could not recover a complete fitted hem boundary')
    edge = list(section.values())
    cx,cy = [sum(p[axis] for p in edge)/len(edge) for axis in (0,1)]
    edge.sort(key=lambda p:math.atan2(p[1]-cy,p[0]-cx))
    edge = resample_closed(edge,64)
    E.set_all_mesh_vertex_positions(band,L.convert_array_to_vector_list([
        u.Vector(p.x+n.x*.48,p.y+n.y*.48,p.z+n.z*.48) for p,n in zip(points,normals)]))
    set_material_ids(band,[2]*len(triangles))
    E.delete_triangles_from_mesh(band,L.convert_array_to_index_list(remove),True)
    REPAIR.compact_mesh(band)
    N.set_per_vertex_normals(band)
    return band,edge


def build_details(reference,source_asset):
    mesh = fitted.read_mesh(source_asset)
    points,triangles = arrays(mesh)
    ids = material_ids(mesh)
    remove = []
    for index,t in enumerate(triangles):
        vertices = [(points[i].x,points[i].y,points[i].z) for i in (t.x,t.y,t.z)]
        if is_old_hem_triangle(vertices,ids[index]):
            remove.append(index)
    # V6's old 40-segment band has 120 triangles and its 5-box buckle has 60.
    # Fail before saving if a different source layout could remove other art.
    if len(remove) != 180:
        raise RuntimeError(f'Expected only old band + buckle (180 triangles), got {len(remove)}')
    E.delete_triangles_from_mesh(mesh,L.convert_array_to_index_list(remove),True)
    REPAIR.compact_mesh(mesh)
    reference_mesh = fitted.read_mesh(reference)
    reference_points,_ = arrays(reference_mesh)

    def front_y(x,z):
        nearby = [p.y for p in reference_points if abs(p.x-x)<.8 and abs(p.z-z)<.8]
        if not nearby:
            nearby = [p.y for p in sorted(reference_points,
                       key=lambda p:(p.x-x)**2+(p.z-z)**2)[:12]]
        return max(nearby)

    band,hem_edge = build_band(reference)
    geometry = fitted.Geometry()
    geometry.tube(hem_edge+hem_edge[:1],.055,3,segments=6)
    straps = []
    for side in (-1,1):
        path = strap_path(side,front_y)
        vertices,faces = closed_strip(path,1.8,.16)
        geometry.add(vertices,faces,2)
        for edge in (-1,1):
            trim_path = [(x+edge*.81,y+.10,z) for x,y,z in path]
            vertices,faces = closed_strip(trim_path,.065,.035)
            geometry.add(vertices,faces,3)
        # Fit the small frame to the strap at its third control point. The
        # leather remains behind it and visible through its open center.
        x,y,z = path[2]
        y += .20
        width,height = 2.25,2.35
        for sign in (-1,1):
            geometry.box((x+sign*width/2,y,z),(.20,.23,height),4)
            geometry.box((x,y,z+sign*height/2),(width,.23,.20),4)
        geometry.box((x,y+.04,z),(.12,.16,height),4)
        # Small rivet near the lower tail, rather than a second large buckle.
        rx,ry,rz = path[-2]
        geometry.box((rx,ry+.12,rz),(.25,.16,.25),4)
        straps.append(dict(side=side,top_cm=path[0][2],bottom_cm=path[-1][2],
                           buckle_center=[x,y,z],width_cm=1.8))
    # Reuse the established box/tube builder with welded V6 normals. This does
    # not call its main(), create source assets, or change its saved files.
    previous_version = fitted.VERSION
    try:
        fitted.VERSION = 'V6'
        additions = geometry.build(reference_mesh)
    finally:
        fitted.VERSION = previous_version
    expected_rig = rig_signature(reference_mesh)
    for part in (mesh,band,additions):
        if rig_signature(part) != expected_rig:
            raise RuntimeError('New crop detail bone hierarchy differs from fitted body')
    E.append_mesh(mesh,band,u.Transform())
    E.append_mesh(mesh,additions,u.Transform())
    REPAIR.compact_mesh(mesh)
    return mesh,dict(removed_old_band_triangles=len(remove),band_range_cm=[HEM,BAND_TOP],
                     retained_v8_detail_triangles=len(triangles)-len(remove),straps=straps)


def save_mesh(mesh,skeleton,path,materials):
    options = u.GeometryScriptCreateNewSkeletalMeshAssetOptions()
    options.use_mesh_bone_proportions = True
    options.enable_recompute_normals = False
    options.enable_recompute_tangents = True
    options.materials = {f'Slot{i}':material for i,material in enumerate(materials)}
    asset,outcome = u.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(
        mesh,skeleton,path,options)
    if asset is None or outcome != u.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError('Could not create '+path)
    if asset.get_editor_property('skeleton') != skeleton:
        raise RuntimeError('New garment switched skeletons')
    actual = asset.get_editor_property('materials')
    if len(actual)!=len(materials) or any(entry.get_editor_property('material_interface')!=material
                                        for entry,material in zip(actual,materials)):
        raise RuntimeError('New garment changed the V8 material slot contract')
    if not u.EditorAssetLibrary.save_loaded_asset(asset):
        raise RuntimeError('Could not save '+path)
    return asset


def main():
    for path in OUTPUTS.values():
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing V9 garment: '+path)
    reference = u.load_asset(REFERENCE)
    sources = {part:u.load_asset(path) for part,path in SOURCES.items()}
    if reference is None or any(asset is None for asset in sources.values()):
        raise RuntimeError('Prepare the fitted reference and Outfit V8 first')
    skeleton = reference.get_editor_property('skeleton')
    materials = {}
    for part,asset in sources.items():
        if asset.get_editor_property('skeleton') != skeleton:
            raise RuntimeError('Outfit V8 uses a different fitted skeleton')
        if asset.get_editor_property('morph_targets'):
            raise RuntimeError('Source garment has artist morphs; a morph-preserving rebuild is required')
        materials[part] = [entry.get_editor_property('material_interface')
                           for entry in asset.get_editor_property('materials')]
        if [m.get_name() if m else None for m in materials[part]] != EXPECTED[part]:
            raise RuntimeError('Unexpected V8 material slots: '+part)
    packages = [REFERENCE,*SOURCES.values()]
    packages += sorted({m.get_path_name().split('.')[0] for slots in materials.values() for m in slots})
    source_hashes = {path:package_hash(path) for path in packages}
    reference_rig = rig_signature(fitted.read_mesh(reference))
    surface,surface_report = build_surface(reference)
    details,detail_report = build_details(reference,sources['Details'])
    results = {}
    for part,mesh in (('Surface',surface),('Details',details)):
        if rig_signature(mesh) != reference_rig:
            raise RuntimeError('Crop rebuilt a different body rig: '+part)
        before = mesh_summary(mesh)
        weights = validate_weights(mesh)
        asset = save_mesh(mesh,skeleton,OUTPUTS[part],materials[part])
        saved = fitted.read_mesh(asset)
        after = mesh_summary(saved)
        if before['triangles'] != after['triangles'] or after['rig'] != reference_rig:
            raise RuntimeError('Saved crop changed triangle count or bone rest transforms: '+part)
        results[part] = dict(asset=OUTPUTS[part],mesh=after,weights=weights,
                             saved_weights=validate_weights(saved))
    if any(package_hash(path)!=digest for path,digest in source_hashes.items()):
        raise RuntimeError('A source package changed during V9 authoring')
    report = dict(version='V9',reference_art='aura/assets/aura-illustrated-rig/torso.png',
        source_package_sha256=source_hashes,source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        helper_sha256={name:hashlib.sha256((ROOT/'tools'/name).read_bytes()).hexdigest()
                       for name in ('stealth_crop_geometry.py','unreal_build_stealth_striker.py')},
        surface=surface_report,details=detail_report,outputs=results,
        original_skeleton=skeleton.get_path_name(),reference_rig=reference_rig,
        preserved='V8 materials, body rest proportions, original neck/jewelry/boots, face/voice, transformations and Mantle cloth solver',
        limits=('Fitted crop and two body-skinned straps, not independently simulated strap cloth. '
                'Surface weights are interpolated from the exact fitted body using the established '
                'outfit method; copied detail weights remain and new detail weights use that same body. '
                'Native motion/cloth and visual inspection remain required; no all-pose clipping claim.'))
    destination = ROOT/'unreal/AuraBody/Saved/Aura/stealth-crop-V9.json'
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(report,indent=2),encoding='utf-8')
    u.log('AURA_CROP_V9_BUILT: '+json.dumps(report))


if __name__ == '__main__':
    main()
