"""Build a face-led, fitted collar while preserving the V10 crop and body rig.

The old collar copied face geometry but inherited nearest-body skin weights;
the recovered body surface stops below the neck. New Neck V11 retains the
original face's 875-bone weights and follows the evaluated Face component.
Body Surface/Details V11 keep the 342-bone body contract. Earlier assets remain.
Run in Unreal Editor Python with GeometryScripting after Outfit V10.
"""
from collections import Counter,defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools import unreal_build_stealth_crop as c
from tools import unreal_build_stealth_garment_detail as finish
from tools.unreal_build_stealth_face_tattoos import SOURCE_FACE

DEST=c.DEST
SOURCES={part:f'{DEST}/SK_Striker{part}_V10' for part in ('Surface','Details')}
OUTPUTS={part:f'{DEST}/SK_Striker{part}_V11' for part in ('Surface','Details','Neck')}
LEATHER=f'{DEST}/M_StrikerCollarLeather_V11'
TOP=148.6
BAND=145.5
OFFSET=.55


def weights(mesh):
    points,_=c.arrays(mesh)
    count=c.rig_signature(mesh)['bones']
    facial=0
    bones=c.B.get_all_bones_info(mesh)[1]
    names={int(b.index):str(b.name) for b in bones}
    for i in range(len(points)):
        _,entries,valid=c.B.get_vertex_bone_weights(mesh,i)
        if not valid or not entries or abs(sum(w.weight for w in entries)-1)>.002:
            raise RuntimeError('Missing or unnormalized collar weights: '+str(i))
        if any(w.bone_index<0 or w.bone_index>=count or w.weight<0 for w in entries):
            raise RuntimeError('Invalid collar bone index')
        facial+=int(any(names[w.bone_index].startswith('FACIAL_') and w.weight>.001 for w in entries))
    return dict(vertices_checked=len(points),facial_weighted_vertices=facial,normalized=True)


def strip_old_neck(asset):
    mesh=c.fitted.read_mesh(asset)
    points,triangles=c.arrays(mesh)
    ids=c.material_ids(mesh)
    remove=[]
    counts=Counter()
    for i,t in enumerate(triangles):
        ps=[points[j] for j in (t.x,t.y,t.z)]
        part=None
        if ids[i]==1 and all(p.z>133 for p in ps):part='neck_panel'
        elif ids[i]==2 and all(145.19<=p.z<=147.51 for p in ps):part='ellipse_band'
        elif ids[i]==4 and all(abs(p.x)<1 and 145.34<=p.z<=147.06 and 4<p.y<7 for p in ps):part='buckle'
        if part:remove.append(i);counts[part]+=1
    if dict(counts)!=dict(neck_panel=1633,ellipse_band=120,buckle=60):
        raise RuntimeError('Old neck layout changed; preserve source: '+str(counts))
    c.E.delete_triangles_from_mesh(mesh,c.L.convert_array_to_index_list(remove),True)
    c.REPAIR.compact_mesh(mesh)
    return mesh,dict(removed=dict(counts),retained_triangles=len(triangles)-len(remove))


def build_neck(face):
    source=c.fitted.read_mesh(face)
    mesh=c.fitted.read_mesh(face)
    # Slice exactly at material/hem boundaries; original skin weights are
    # interpolated by the cutter, never replaced by nearest-body weights.
    for z in (134.7,140.0,BAND,TOP):c.slice_at(mesh,z)
    options=u.GeometryScriptMeshPlaneSliceOptions(fill_holes=False,fill_spans=False,gap_width=0)
    for angle in (-45,45):
        u.GeometryScript_MeshBooleans.apply_mesh_plane_slice(mesh,
            u.Transform(location=u.Vector(0,0,147),rotation=u.Rotator(pitch=angle)),options)
    for x in (-7,7):
        u.GeometryScript_MeshBooleans.apply_mesh_plane_slice(mesh,
            u.Transform(location=u.Vector(x,0,0),rotation=u.Rotator(pitch=90)),options)
    c.REPAIR.compact_mesh(mesh)
    points,triangles=c.arrays(mesh)
    normals=c.L.convert_vector_list_to_array(c.N.get_mesh_per_vertex_normals(mesh,True)[1])
    # Coincident cut vertices share the same offset, avoiding thin seam cracks.
    sums=defaultdict(lambda:[0.,0.,0.])
    for p,n in zip(points,normals):
        key=tuple(round(v,5) for v in (p.x,p.y,p.z))
        for j,value in enumerate((n.x,n.y,n.z)):sums[key][j]+=value
    displaced=[]
    for p in points:
        n=sums[tuple(round(v,5) for v in (p.x,p.y,p.z))]
        scale=OFFSET/max(math.sqrt(sum(v*v for v in n)),1e-9)
        displaced.append(u.Vector(p.x+n[0]*scale,p.y+n[1]*scale,p.z+n[2]*scale))
    ids=[];remove=[];edge={}
    for i,t in enumerate(triangles):
        ix=(t.x,t.y,t.z)
        x,z=[sum(getattr(points[j],axis) for j in ix)/3 for axis in ('x','z')]
        ids.append(2 if z>=BAND else 1)
        if not (134.7<=z<=TOP and abs(x)<max(7,147-z)):
            remove.append(i)
        else:
            for j in ix:
                if abs(points[j].z-TOP)<.005:
                    p=displaced[j]
                    edge[tuple(round(v,5) for v in (points[j].x,points[j].y,points[j].z))]=(p.x,p.y,p.z)
    if len(edge)<20:raise RuntimeError('No complete fitted collar top boundary')
    c.set_material_ids(mesh,ids)
    c.E.set_all_mesh_vertex_positions(mesh,c.L.convert_array_to_vector_list(displaced))
    c.E.delete_triangles_from_mesh(mesh,c.L.convert_array_to_index_list(remove),True)
    c.REPAIR.compact_mesh(mesh)
    c.N.set_per_vertex_normals(mesh)
    before=weights(mesh)
    if before['facial_weighted_vertices']<100:
        raise RuntimeError('The new collar lost original facial neck weights')
    # A fine violet binding and small buckle use the same face weight source.
    ring=list(edge.values())
    cx,cy=[sum(p[k] for p in ring)/len(ring) for k in (0,1)]
    ring.sort(key=lambda p:math.atan2(p[1]-cy,p[0]-cx))
    ring=c.resample_closed(ring,64)
    detail=c.fitted.Geometry()
    detail.tube(ring+ring[:1],.035,3,segments=6)
    original_points,_=c.arrays(source)
    nearby=[p.y for p in original_points if abs(p.x)<.8 and abs(p.z-147.05)<.8]
    if not nearby:raise RuntimeError('Missing actual neck front for buckle')
    buckle_y=max(nearby)+OFFSET+.28
    detail.buckle(0,buckle_y,147.05,1.35,1.25)
    version=c.fitted.VERSION
    try:
        c.fitted.VERSION='V6'
        additions=detail.build(source)
    finally:c.fitted.VERSION=version
    if c.rig_signature(additions)!=c.rig_signature(source):
        raise RuntimeError('Collar hardware switched to another rig')
    c.E.append_mesh(mesh,additions,u.Transform())
    c.REPAIR.compact_mesh(mesh)
    return mesh,dict(top_cm=TOP,band_start_cm=BAND,clearance_cm=OFFSET,
                     shell_weights=before,buckle_y=buckle_y,
                     binding='Original face skin weights; actual evaluated Face leader required')


def main():
    for path in (*OUTPUTS.values(),LEATHER):
        if u.EditorAssetLibrary.does_asset_exist(path):raise RuntimeError('Preserving existing asset: '+path)
    face=u.load_asset(SOURCE_FACE)
    body=u.load_asset(c.REFERENCE)
    sources={key:u.load_asset(path) for key,path in SOURCES.items()}
    if face is None or body is None or any(v is None for v in sources.values()):
        raise RuntimeError('Missing original fitted sources')
    body_rig=c.rig_signature(c.fitted.read_mesh(body))
    face_rig=c.rig_signature(c.fitted.read_mesh(face))
    if body_rig['bones']!=342 or face_rig['bones']!=875:
        raise RuntimeError('Original fitted rigs changed')
    if sources['Details'].get_editor_property('morph_targets'):
        raise RuntimeError('Preserve artist-added detail morphs; custom edit required')
    mats={part:[slot.get_editor_property('material_interface') for slot in asset.get_editor_property('materials')]
          for part,asset in sources.items()}
    expected={
        'Surface':['M_StrikerSkinV6','M_StrikerAngularPanels_V10','M_StrikerCropLeather_V10','M_StrikerAngularPanels_V10','M_StrikerBrushedMetal_V8'],
        'Details':['M_StrikerSkinV6','M_StrikerAngularPanels_V10','M_StrikerCropLeather_V10','M_StrikerVioletTrim_V8','M_StrikerBrushedMetal_V8']}
    for part in mats:
        if [m.get_name() if m else None for m in mats[part]]!=expected[part]:
            raise RuntimeError('Unexpected accepted material layout: '+part)
    packages=[SOURCE_FACE,c.REFERENCE,*SOURCES.values()]
    packages+=sorted({m.get_path_name().split('.')[0] for slots in mats.values() for m in slots})
    hashes={path:c.package_hash(path) for path in packages}
    details,removed=strip_old_neck(sources['Details'])
    neck,neck_report=build_neck(face)
    if c.rig_signature(details)!=body_rig or c.rig_signature(neck)!=face_rig:
        raise RuntimeError('Garment reference skeleton changed')
    shader=finish.LEATHER_SHADER.replace('abs(z-145.45),abs(z-147.25)','abs(z-145.65),abs(z-148.40)')
    leather=finish.author_material(finish.LEATHER,LEATHER,shader,.0,.28)
    mats['Neck']=list(mats['Details']);mats['Neck'][2]=leather
    signature=finish.geometry_signature(sources['Surface'])
    surface=u.EditorAssetLibrary.duplicate_asset(SOURCES['Surface'],OUTPUTS['Surface'])
    if surface is None or not u.EditorAssetLibrary.save_loaded_asset(surface):raise RuntimeError('Could not duplicate body surface')
    if finish.geometry_signature(surface)!=signature:raise RuntimeError('Body surface changed')
    reports={}
    for part,mesh,skeleton,rig in (
        ('Details',details,body.get_editor_property('skeleton'),body_rig),
        ('Neck',neck,face.get_editor_property('skeleton'),face_rig)):
        before=c.mesh_summary(mesh)
        asset=c.save_mesh(mesh,skeleton,OUTPUTS[part],mats[part])
        saved=c.fitted.read_mesh(asset)
        after=c.mesh_summary(saved)
        if after['rig']!=rig or after['triangles']!=before['triangles']:
            raise RuntimeError('Saved garment changed topology/rest pose: '+part)
        reports[part]=dict(mesh=after,weights=weights(saved))
    if any(c.package_hash(path)!=digest for path,digest in hashes.items()):raise RuntimeError('Source assets changed')
    report=dict(version='V11',body_garments=[OUTPUTS['Surface'],OUTPUTS['Details']],
        face_garments=[OUTPUTS['Neck']],surface_geometry_unchanged=signature,
        removed_old_neck=removed,neck=neck_report,outputs=reports,
        materials={p:[m.get_path_name() for m in slots] for p,slots in mats.items()},
        source_package_sha256=hashes,
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        preserved='Body proportions, crop hem, abdomen, panels, straps, pendant, chains and lower hardware. Original source packages and body/face rigs.',
        limits='Face-led fitted neck fabric, not a new cloth solver. Native posed fit, leader binding, movement and transformation checks remain required.')
    (ROOT/'unreal/AuraBody/Saved/Aura/stealth-collar-V11.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_COLLAR_V11_BUILT: '+json.dumps(report))


if __name__=='__main__':main()
