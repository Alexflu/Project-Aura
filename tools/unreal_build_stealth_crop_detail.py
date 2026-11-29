"""Author Outfit V10 angular panels, violet straps and a faceted pendant.

Run in UE 5.6 Editor Python after the accepted fitted Outfit V9. New assets only:
  /Game/Aura/Wardrobe/StealthStriker/SK_StrikerSurface_V10
  /Game/Aura/Wardrobe/StealthStriker/SK_StrikerDetails_V10
  /Game/Aura/Wardrobe/StealthStriker/M_StrikerAngularPanels_V10
  /Game/Aura/Wardrobe/StealthStriker/M_StrikerCropLeather_V10

Surface slots 1/3 and Details slot 1 use AngularPanels_V10; both slot 2 use
CropLeather_V10. Skin slot 0, Details violet slot 3 and both metal slots 4 retain
their V8 materials. The runtime Tattoo V10 override still owns exposed skin.

Surface is an exact geometry duplicate of V9. Details retain the accepted 116 cm
hem, body-fitted band, hanging straps, neck and all hardware except the original
six pendant triangles. Only that bounded piece is replaced by a small closed
kite with flat facet normals and a thin metal setting. The existing chain and
its attachment remain. New vertices bind to the same fitted 342-bone body.

No face, hair, body skin, voice, wardrobe transformation or cloth-solver edit.
Manifest: Saved/Aura/stealth-crop-detail-V10.json. Native visual/motion checks
remain necessary. Generated fitted assets retain their Epic license terms.
"""

import hashlib
import json
from pathlib import Path
import sys

import unreal as u


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools import unreal_build_stealth_crop as crop
from tools import unreal_build_stealth_garment_detail as finish
from tools.stealth_crop_detail_geometry import (
    is_old_pendant, pendant_geometry, setting_geometry,
)

DEST = crop.DEST
SOURCES = {part:f'{DEST}/SK_Striker{part}_V9' for part in ('Surface','Details')}
OUTPUTS = {part:f'{DEST}/SK_Striker{part}_V10' for part in SOURCES}
FABRIC = f'{DEST}/M_StrikerAngularPanels_V10'
LEATHER = f'{DEST}/M_StrikerCropLeather_V10'


def replace_once(code,old,new):
    if code.count(old) != 1:
        raise RuntimeError('V8 garment shader changed; review the V10 patch anchor')
    return code.replace(old,new)


def fabric_shader():
    code = finish.FABRIC_SHADER
    start = code.index('float mainLine = ')
    end = code.index('float legLine = ',start)
    code = code[:start] + r'''
// Move the reference's angular shoulder-side panel inward from the armhole.
// All four corners sit on the fitted halter, instead of losing the top outline
// beyond its edge. A quiet plum inset makes the construction visibly distinct.
float2 a=float2(7.4,132.8), b=float2(10.9,135.3);
float2 c=float2(12.4,133.8), d=float2(9.1,130.9);
float4 sides=float4((b.x-a.x)*(q.y-a.y)-(b.y-a.y)*(q.x-a.x),
                    (c.x-b.x)*(q.y-b.y)-(c.y-b.y)*(q.x-b.x),
                    (d.x-c.x)*(q.y-c.y)-(d.y-c.y)*(q.x-c.x),
                    (a.x-d.x)*(q.y-d.y)-(a.y-d.y)*(q.x-d.x));
sides/=float4(length(b-a),length(c-b),length(d-c),length(a-d));
float signedPanel=max(max(sides.x,sides.y),max(sides.z,sides.w));
float panelAA=max(.6*fwidth(signedPanel),.015);
float inset=(1-smoothstep(-panelAA,panelAA,signedPanel))*front;
color=lerp(color,float3(.048,.018,.080),inset*.92);
roughness=lerp(roughness,.47,inset);
float panelLine=min(min(art.segment(q,a,b),art.segment(q,b,c)),
                    min(art.segment(q,c,d),art.segment(q,d,a)));
float lowerLine=min(art.segment(q,float2(8.1,116.0),float2(8.8,124.0)),
                    art.segment(q,float2(8.8,124.0),d));
float chestLine=min(panelLine,lowerLine);
''' + code[end:]
    # Lower garments keep their established line widths and finishes. The new
    # upper outline is wider only within the four-sided shoulder-side inset.
    code = replace_once(code,'float piping = art.stroke(distance,.125)*front;',
        'float piping = max(art.stroke(distance,.125),art.stroke(panelLine,.16))*front;')
    code = replace_once(code,'float3(.245,.034,.43)',
        'lerp(float3(.245,.034,.43),float3(.285,.042,.49),art.band(z,115.8,138.0))')
    return code


def leather_shader():
    code = replace_once(finish.LEATHER_SHADER,
        'd=min(d,min(abs(z-108.95),abs(z-111.05)));',
        'd=min(d,min(abs(z-116.18),abs(z-117.82)));')
    return replace_once(code,'return float4(color,roughness);',r'''
// Layered binding follows the accepted fitted band. A dark edge, satin center
// and narrow upper welt clarify its construction without adding a floating belt.
float cropBand=art.band(z,115.9,118.2)*bodyStraps;
float bandCenter=1-smoothstep(.30,.53,abs(z-117.0));
float3 bandColor=lerp(float3(.006,.008,.013),float3(.028,.027,.040),bandCenter);
float upperWelt=art.stroke(abs(z-117.72),.085);
bandColor=lerp(bandColor,float3(.057,.048,.079),upperWelt*.75);
color=lerp(color,bandColor,cropBand);
roughness=lerp(roughness,lerp(.48,.34,bandCenter),cropBand);

// Violet-faced hanging straps with the accepted black leather borders. This
// mask follows their tapered rest-space path; metal buckles/rivets are separate.
float strapEnd=P.x<0?108.2:107.6;
float t=saturate((117.75-z)/(117.75-strapEnd));
float pathX=10.6+.30*t*t;
float strapFace=(1-smoothstep(.57,.77,abs(x-pathX)))
                *art.band(z,strapEnd-.1,117.85)*front;
color=lerp(color,float3(.115,.018,.21),strapFace);
roughness=lerp(roughness,.43,strapFace);
return float4(color,roughness);
''')


def mesh_part(points,triangles,material,reference):
    mesh = u.DynamicMesh()
    buffers = u.GeometryScriptSimpleMeshBuffers()
    buffers.vertices = [u.Vector(*p) for p in points]
    buffers.triangles = [u.IntVector(*t) for t in triangles]
    buffers.uv0 = [u.Vector2D(p[0]/3,(p[2]-123.8)/4.9) for p in points]
    crop.E.append_buffers_to_mesh(mesh,buffers,material,True)
    # Separate normal-overlay elements keep the gem visibly faceted after the
    # skeletal asset build; whole-outfit normals are never recomputed here.
    crop.N.set_per_face_normals(mesh)
    crop.B.transfer_bone_weights_from_mesh(reference,mesh)
    return mesh


def replace_pendant(asset,reference):
    mesh = crop.fitted.read_mesh(asset)
    points,triangles = crop.arrays(mesh)
    ids = crop.material_ids(mesh)
    remove = []
    original_points = set()
    for index,triangle in enumerate(triangles):
        vertices = [(points[i].x,points[i].y,points[i].z)
                    for i in (triangle.x,triangle.y,triangle.z)]
        if is_old_pendant(vertices,ids[index]):
            remove.append(index)
            original_points.update(tuple(round(value,4) for value in p) for p in vertices)
    if len(remove)!=6 or len(original_points)!=5:
        raise RuntimeError(f'Expected exactly the old six-triangle pendant, got {len(remove)} / {len(original_points)}')
    low = min(original_points,key=lambda p:p[2])
    if abs(low[0])>.001 or abs(low[2]-123.8)>.001:
        raise RuntimeError('Original pendant anchor changed')
    base_y = low[1]
    crop.E.delete_triangles_from_mesh(mesh,crop.L.convert_array_to_index_list(remove),True)
    crop.REPAIR.compact_mesh(mesh)
    pieces = []
    for name,builder,material in (('faceted_kite',pendant_geometry,3),
                                 ('thin_setting',setting_geometry,4)):
        vertices,faces = builder(base_y)
        if any(abs(x)>1.25 or not (123.65<=z<=128.81) or not (base_y-.51<=y<=base_y+.65)
               for x,y,z in vertices):
            raise RuntimeError('Pendant exceeded the accepted small sternum region')
        part = mesh_part(vertices,faces,material,reference)
        if crop.rig_signature(part)!=crop.rig_signature(reference):
            raise RuntimeError('Pendant uses a different body rig')
        crop.validate_weights(part)
        crop.E.append_mesh(mesh,part,u.Transform())
        pieces.append(dict(name=name,triangles=len(faces),vertices=len(vertices)))
    crop.REPAIR.compact_mesh(mesh)
    if len(crop.arrays(mesh)[1]) != len(triangles)-6+48:
        raise RuntimeError('Unexpected topology change outside pendant replacement')
    return mesh,dict(removed_triangles=6,retained_v9_triangles=len(triangles)-6,
                     chain_geometry_preserved=True,base_y=base_y,pieces=pieces,
                     allowed_bounds=dict(abs_x_cm=1.25,z_cm=[123.65,128.81],
                                         y_relative_to_anchor_cm=[-.51,.65]))


def assign_materials(asset,materials):
    slots = asset.get_editor_property('materials')
    for index,material in enumerate(materials):
        entry = slots[index]
        entry.set_editor_property('material_interface',material)
        slots[index] = entry
    asset.set_editor_property('materials',slots)
    if any(entry.get_editor_property('material_interface')!=material for entry,material in
           zip(asset.get_editor_property('materials'),materials)):
        raise RuntimeError('V10 material assignment failed')


def main():
    for path in (*OUTPUTS.values(),FABRIC,LEATHER):
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing V10 asset: '+path)
    reference_asset = u.load_asset(crop.REFERENCE)
    sources = {part:u.load_asset(path) for part,path in SOURCES.items()}
    if reference_asset is None or any(asset is None for asset in sources.values()):
        raise RuntimeError('Prepare the accepted Outfit V9 and fitted reference first')
    reference = crop.fitted.read_mesh(reference_asset)
    skeleton = reference_asset.get_editor_property('skeleton')
    rig = crop.rig_signature(reference)
    materials = {}
    for part,asset in sources.items():
        if asset.get_editor_property('skeleton')!=skeleton:
            raise RuntimeError('V9 garment skeleton changed')
        if part=='Details' and asset.get_editor_property('morph_targets'):
            raise RuntimeError('Artist garment morphs need a morph-preserving detail edit')
        materials[part] = [slot.get_editor_property('material_interface')
                           for slot in asset.get_editor_property('materials')]
        if [m.get_name() if m else None for m in materials[part]]!=crop.EXPECTED[part]:
            raise RuntimeError('Unexpected accepted V9 material layout: '+part)
        if crop.rig_signature(crop.fitted.read_mesh(asset))!=rig:
            raise RuntimeError('V9 garment rest pose changed')
    packages = [crop.REFERENCE,*SOURCES.values()]
    packages += sorted({m.get_path_name().split('.')[0] for slots in materials.values() for m in slots})
    source_hashes = {path:crop.package_hash(path) for path in packages}
    surface_before = finish.geometry_signature(sources['Surface'])
    # Prepare and validate the bounded geometry before creating any destination.
    details,pendant = replace_pendant(sources['Details'],reference)
    fabric = finish.author_material(finish.FABRIC,FABRIC,fabric_shader(),.0,.25)
    leather = finish.author_material(finish.LEATHER,LEATHER,leather_shader(),.0,.28)
    for part in materials:
        materials[part][1] = fabric
        materials[part][2] = leather
    materials['Surface'][3] = fabric
    surface = u.EditorAssetLibrary.duplicate_asset(SOURCES['Surface'],OUTPUTS['Surface'])
    if surface is None:
        raise RuntimeError('Could not duplicate accepted V9 body surface')
    assign_materials(surface,materials['Surface'])
    if not u.EditorAssetLibrary.save_loaded_asset(surface):
        raise RuntimeError('Could not save V10 body surface')
    surface_after = finish.geometry_signature(surface)
    if surface_after!=surface_before:
        raise RuntimeError('V10 changed accepted crop/body surface geometry')
    detail_asset = crop.save_mesh(details,skeleton,OUTPUTS['Details'],materials['Details'])
    saved_details = crop.fitted.read_mesh(detail_asset)
    detail_summary = crop.mesh_summary(saved_details)
    if detail_summary['rig']!=rig or detail_summary['triangles']!=len(crop.arrays(details)[1]):
        raise RuntimeError('Saved pendant detail changed topology or fitted rest pose')
    weights = crop.validate_weights(saved_details)
    if any(crop.package_hash(path)!=digest for path,digest in source_hashes.items()):
        raise RuntimeError('Accepted V9 source packages changed')
    report = dict(version='V10',reference_art='aura/assets/aura-illustrated-rig/torso.png',
        garments=OUTPUTS,materials={part:[m.get_path_name() for m in slots] for part,slots in materials.items()},
        surface_geometry_unchanged=surface_after,details=detail_summary,pendant=pendant,
        detail_weights=weights,reference_rig=rig,source_package_sha256=source_hashes,
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        helper_sha256={name:hashlib.sha256((ROOT/'tools'/name).read_bytes()).hexdigest()
                       for name in ('stealth_crop_detail_geometry.py','unreal_build_stealth_crop.py',
                                    'unreal_build_stealth_garment_detail.py')},
        preserved='116 cm crop hem, clean abdomen/skin slot, fitted band/straps, original 342-bone rest pose, chain, other outfit shapes, transformations and cloth solver',
        limits='Material panel refinement plus a bounded faceted pendant. Straps still use body skinning; no new cloth simulation. Native appearance/motion validation remains required.')
    destination = ROOT/'unreal/AuraBody/Saved/Aura/stealth-crop-detail-V10.json'
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(report,indent=2),encoding='utf-8')
    u.log('AURA_CROP_DETAIL_V10_BUILT: '+json.dumps(report))


if __name__=='__main__':
    main()
