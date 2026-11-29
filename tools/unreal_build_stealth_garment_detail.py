"""Author fitted Stealth Striker outfit V8 with Unreal Editor Python.

Design reference: the illustrated rig's torso.png and pelvis.png. The center
fabric stays quiet; darker binding, satin leather panels, narrow violet piping,
and subdued metal distinguish the existing crop, shorts, straps and boots.
There is no procedural noise, emissive trim, normal/displacement map, or geometry
edit. In particular this pass does not shorten V7's lower crop silhouette.

Run after outfit V7. All outputs are new assets below
/Game/Aura/Wardrobe/StealthStriker; existing versions are never overwritten:

* SK_StrikerSurface_V8 and SK_StrikerDetails_V8 duplicate their V7 counterparts.
* Surface slots 1/3 and Details slot 1 use M_StrikerPanelFabric_V8.
* Both slot 2 use M_StrikerLeather_V8; both slot 4 use
  M_StrikerBrushedMetal_V8. Details slot 3 uses M_StrikerVioletTrim_V8.
* Both slot 0 remain unchanged, including the runtime tattoo-skin override.

Only SkeletalMesh.materials is assigned on the duplicates. Vertices, triangles,
LODs, bone weights, skeleton, morph targets and cloth data are carried through by
duplicate_asset. LOD0 positions/triangles are additionally compared after saving.
The loose Mantle's transformations, simulation and collision assets are separate
and untouched. Manifest: Saved/Aura/stealth-garment-detail-V8.json.

Generated fitted assets remain subject to Epic's terms, not the source MIT
license. Run native outfit/cloth and conversation checks before selecting V8.
"""

import hashlib
import json
from pathlib import Path
import struct

import unreal as u


ROOT = Path(__file__).resolve().parents[1]
DEST = '/Game/Aura/Wardrobe/StealthStriker'
FABRIC = f'{DEST}/M_StrikerPanelFabric_V8'
LEATHER = f'{DEST}/M_StrikerLeather_V8'
VIOLET = f'{DEST}/M_StrikerVioletTrim_V8'
METAL = f'{DEST}/M_StrikerBrushedMetal_V8'

# Rest-space centimeters keep the authored panel lines attached to the actual
# skinned fabric. Width derivatives soften distant lines instead of stippling.
DRAWING = r'''
struct GarmentDrawing {
    float segment(float2 p, float2 a, float2 b) {
        float2 ab = b-a;
        return length(p-a-ab*saturate(dot(p-a,ab)/max(dot(ab,ab),1e-6)));
    }
    float stroke(float distance, float halfWidth) {
        float aa = max(.65*fwidth(distance), .015);
        return 1-smoothstep(halfWidth-aa, halfWidth+aa, distance);
    }
    float band(float z, float lo, float hi) {
        return smoothstep(lo,lo+.25,z)*(1-smoothstep(hi-.25,hi,z));
    }
};
GarmentDrawing art;
float x = abs(P.x);
float z = P.z;
float2 q = float2(x,z);
float front = smoothstep(2.5,4.5,P.y);
'''

FABRIC_SHADER = DRAWING + r'''
float torso = art.band(z,110.5,146.2);
float shorts = art.band(z,77.5,96.5);
float legs = art.band(z,32.5,71.5);
float boots = 1-smoothstep(33.0,34.0,z);
float fittedLine = 8.5+(z-117.0)*.16;
float sidePanel = smoothstep(fittedLine-.30,fittedLine+.30,x);
float leather = saturate(torso*sidePanel + shorts*.86 + legs*.38 + boots);

// Tailored center fabric and satin leather are materially different even where
// they share one continuous mesh. No painted wrinkles or animated UV noise.
float3 color = lerp(float3(.009,.010,.015),float3(.018,.019,.027),leather);
float roughness = lerp(.73,.43,leather);

float mainLine = art.segment(q,float2(7.51,110.8),float2(10.90,132.0));
float upperLine = min(art.segment(q,float2(10.90,132.0),float2(13.05,133.75)),
                      art.segment(q,float2(13.05,133.75),float2(11.65,135.0)));
float chestLine = min(mainLine,upperLine);
float legLine = art.segment(q,float2(14.8,33.0),float2(14.8,70.8));
float distance = min(chestLine,legLine);
float piping = art.stroke(distance,.125)*front;
float pipingSeat = art.stroke(distance,.27)*front;
color = lerp(color,float3(.003,.004,.007),pipingSeat*.78);
color = lerp(color,float3(.245,.034,.43),piping);
roughness = lerp(roughness,.46,piping);

// The diagonal halter edge has quiet dark binding, with a finer purple thread
// just inside it. Keep the central chest clear around the existing pendant.
float armhole = abs(x+z-146.6)*.7071;
float armholeRegion = art.band(z,130.0,142.7)*front;
float binding = art.stroke(armhole,.34)*armholeRegion;
float edgeThread = art.stroke(abs(x+z-146.05)*.7071,.055)*armholeRegion;
color = lerp(color,float3(.004,.005,.009),binding*.8);
color = lerp(color,float3(.09,.014,.16),edgeThread*.72);
roughness = lerp(roughness,.51,binding);

// Two short construction seams define the shorts' pockets and fly. Their
// charcoal stitching supports the silhouette without creating a repeated motif.
float pocketLine = min(art.segment(q,float2(7.2,94.4),float2(12.4,90.9)),
                       art.segment(q,float2(12.4,90.9),float2(16.6,91.2)));
float flyLine = art.segment(float2(P.x,z),float2(1.4,94.4),float2(1.4,86.7));
float construction = art.stroke(min(pocketLine,flyLine),.065)*front*shorts;
color = lerp(color,float3(.040,.041,.054),construction*.7);
float outerShort = art.stroke(art.segment(q,float2(16.4,79.1),float2(17.8,93.6)),.085);
color = lerp(color,float3(.14,.021,.25),outerShort*front*shorts*.85);

// Darker toe caps and one restrained vamp seam make the original boot loft read
// as assembled leather, retaining the existing laces, welts and buckle geometry.
float toe = smoothstep(10.0,14.0,P.y)*(1-smoothstep(9.0,12.0,z))*boots;
color = lerp(color,float3(.008,.010,.015),toe*.75);
roughness = lerp(roughness,.37,toe);
float vampSeam = art.stroke(abs(P.y-13.1),.07)*art.band(z,6.0,10.5)*boots;
color = lerp(color,float3(.032,.035,.046),vampSeam*.7);
return float4(color,roughness);
'''

LEATHER_SHADER = DRAWING + r'''
float3 color = float3(.012,.015,.021);
float roughness = .40;
// Edge burnishing follows the real collar, waist, thigh and boot strap bands.
// The arm gauntlets receive their own cuff mask, avoiding stripes across them.
float d = 100.0;
d=min(d,min(abs(z-145.45),abs(z-147.25)));
d=min(d,min(abs(z-108.95),abs(z-111.05)));
d=min(d,min(abs(z-96.65),abs(z-99.75)));
d=min(d,min(abs(z-76.95),abs(z-78.75)));
d=min(d,min(abs(z-69.25),abs(z-71.75)));
d=min(d,min(abs(z-63.95),abs(z-65.75)));
d=min(d,min(abs(z-16.22),abs(z-17.78)));
d=min(d,min(abs(z-22.72),abs(z-24.28)));
d=min(d,min(abs(z-28.22),abs(z-29.78)));
float bodyStraps = 1-smoothstep(25.0,27.0,x);
float edge = art.stroke(d,.085)*bodyStraps;
float cuff = art.stroke(min(abs(z-91.35),abs(z-112.65)),.12)*smoothstep(34.0,37.0,x);
edge=max(edge,cuff);
color=lerp(color,float3(.032,.036,.048),edge*.8);
roughness=lerp(roughness,.49,edge);
// The platform sole stays matte; smooth leather above catches broader light.
float sole=1-smoothstep(4.0,5.0,z);
color=lerp(color,float3(.004,.005,.008),sole);
roughness=lerp(roughness,.78,sole);
return float4(color,roughness);
'''

VIOLET_SHADER = r'''
// A satin violet finish unifies the pendant, boot welts and small hip accents.
// It is reflective color, not an emissive strip.
return float4(.21,.027,.37,.43);
'''

METAL_SHADER = r'''
// Brushed gunmetal keeps chains/buckles readable without chrome-white glare.
return float4(.135,.15,.18,.38);
'''

MATERIALS = (
    (f'{DEST}/M_StrikerFabricV5', FABRIC, FABRIC_SHADER, .0, .25),
    (f'{DEST}/M_StrikerStraps', LEATHER, LEATHER_SHADER, .0, .28),
    (f'{DEST}/M_StrikerViolet', VIOLET, VIOLET_SHADER, .08, .27),
    (f'{DEST}/M_StrikerHardware', METAL, METAL_SHADER, .78, .42),
)

EXPECTED = {
    'Surface': {1:'M_StrikerContinuousSeams_V7', 2:'M_StrikerStraps',
                3:'M_StrikerContinuousSeams_V7', 4:'M_StrikerHardware'},
    'Details': {1:'M_StrikerFabricV5', 2:'M_StrikerStraps',
                3:'M_StrikerViolet', 4:'M_StrikerHardware'},
}
REPLACEMENTS = {
    'Surface': {1:FABRIC, 2:LEATHER, 3:FABRIC, 4:METAL},
    'Details': {1:FABRIC, 2:LEATHER, 3:VIOLET, 4:METAL},
}


def geometry_signature(mesh):
    """Read-only LOD0 positions/topology; copying does not rebuild the asset."""
    dynamic, outcome = u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(
        mesh, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(),
        u.GeometryScriptMeshReadLOD())
    if outcome != u.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError('Could not inspect geometry: '+mesh.get_path_name())
    query = u.GeometryScript_MeshQueries
    lists = u.GeometryScript_List
    points = lists.convert_vector_list_to_array(query.get_all_vertex_positions(dynamic,False)[1])
    triangles = lists.convert_triangle_list_to_array(query.get_all_triangle_indices(dynamic,False)[1])
    digest = hashlib.sha256()
    for p in points:
        digest.update(struct.pack('<ddd',p.x,p.y,p.z))
    for t in triangles:
        digest.update(struct.pack('<iii',t.x,t.y,t.z))
    return dict(vertices=len(points), triangles=len(triangles), sha256=digest.hexdigest())


def author_material(source, path, code, metallic, specular):
    mat = u.EditorAssetLibrary.duplicate_asset(source,path)
    if mat is None:
        raise RuntimeError('Could not duplicate material: '+source)
    lib = u.MaterialEditingLibrary
    lib.delete_all_material_expressions(mat)
    lib.set_material_usage(mat,u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    lib.set_material_usage(mat,u.MaterialUsage.MATUSAGE_MORPH_TARGETS)

    def node(kind):
        return lib.create_material_expression(mat,kind)

    def link(a,output,b,input_name):
        if not lib.connect_material_expressions(a,output,b,input_name):
            raise RuntimeError('Could not connect garment shader: '+input_name)

    def property_link(expression,prop):
        if not lib.connect_material_property(expression,'',prop):
            raise RuntimeError('Could not assign garment material property: '+str(prop))

    position = node(u.MaterialExpressionPreSkinnedPosition)
    interpolator = node(u.MaterialExpressionVertexInterpolator)
    shader = node(u.MaterialExpressionCustom)
    shader.set_editor_property('description','Aura illustrated garment V8 color + roughness')
    shader.set_editor_property('code',code)
    shader.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT4)
    entry = u.CustomInput()
    entry.set_editor_property('input_name','P')
    shader.set_editor_property('inputs',[entry])
    link(position,'',interpolator,'VS')
    link(interpolator,'',shader,'P')
    for channels,prop in ((('r','g','b'),u.MaterialProperty.MP_BASE_COLOR),
                          (('a',),u.MaterialProperty.MP_ROUGHNESS)):
        mask = node(u.MaterialExpressionComponentMask)
        for channel in ('r','g','b','a'):
            mask.set_editor_property(channel,channel in channels)
        # Empty input name is Unreal's documented first-input path; unlike the
        # shortened editor pin label, it is stable for ComponentMask nodes.
        link(shader,'',mask,'')
        property_link(mask,prop)
    for value,prop in ((metallic,u.MaterialProperty.MP_METALLIC),
                       (specular,u.MaterialProperty.MP_SPECULAR)):
        constant = node(u.MaterialExpressionConstant)
        constant.set_editor_property('r',value)
        property_link(constant,prop)
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):
        raise RuntimeError('Could not save material: '+path)
    return mat


def main():
    destinations = [entry[1] for entry in MATERIALS]
    destinations += [f'{DEST}/SK_Striker{part}_V8' for part in EXPECTED]
    for path in destinations:
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing V8 asset: '+path)
    for source,_,_,_,_ in MATERIALS:
        if u.load_asset(source) is None:
            raise RuntimeError('Prepare fitted wardrobe V7 first; missing '+source)

    sources = {}
    before = {}
    for part,expected in EXPECTED.items():
        source = u.load_asset(f'{DEST}/SK_Striker{part}_V7')
        if source is None:
            raise RuntimeError('Prepare fitted wardrobe V7 first: '+part)
        slots = source.get_editor_property('materials')
        if len(slots) != 5:
            raise RuntimeError('Unexpected V7 garment slot count: '+part)
        for index,name in expected.items():
            material = slots[index].get_editor_property('material_interface')
            if material is None or material.get_name() != name:
                raise RuntimeError(f'Unexpected V7 {part} material in slot {index}')
        sources[part] = source
        before[part] = geometry_signature(source)

    authored = {path:author_material(source,path,code,metallic,specular)
                for source,path,code,metallic,specular in MATERIALS}
    geometry_checks = {}
    for part,source in sources.items():
        path = f'{DEST}/SK_Striker{part}_V8'
        mesh = u.EditorAssetLibrary.duplicate_asset(source.get_path_name(),path)
        if mesh is None:
            raise RuntimeError('Could not duplicate V7 garment: '+part)
        slots = mesh.get_editor_property('materials')
        skin = slots[0].get_editor_property('material_interface')
        for index,material_path in REPLACEMENTS[part].items():
            entry = slots[index]
            entry.set_editor_property('material_interface',authored[material_path])
            slots[index] = entry
        mesh.set_editor_property('materials',slots)
        assigned = mesh.get_editor_property('materials')
        for index,material_path in REPLACEMENTS[part].items():
            if assigned[index].get_editor_property('material_interface') != authored[material_path]:
                raise RuntimeError(f'Garment material assignment failed: {part} slot {index}')
        if (assigned[0].get_editor_property('material_interface') != skin or
                mesh.get_editor_property('skeleton') != source.get_editor_property('skeleton')):
            raise RuntimeError('Garment skin or skeleton changed: '+part)
        if not u.EditorAssetLibrary.save_loaded_asset(mesh):
            raise RuntimeError('Could not save garment: '+part)
        after = geometry_signature(mesh)
        if after != before[part]:
            raise RuntimeError('Garment positions or topology changed: '+part)
        geometry_checks[part] = dict(source=source.get_path_name(),destination=path,
                                    lod0=after,positions_and_triangles_identical=True)

    report = dict(
        version='V8', source_version='V7', garments=destinations[-2:],
        materials={part:{str(k):v for k,v in slots.items()} for part,slots in REPLACEMENTS.items()},
        reference_art=['aura/assets/aura-illustrated-rig/torso.png',
                       'aura/assets/aura-illustrated-rig/pelvis.png'],
        geometry_checks=geometry_checks, mesh_changes='materials only on duplicate_asset copies',
        skin_slot_preserved=True, geometry_changed=False, skin_weights_changed=False,
        morph_targets_changed=False, transformations_changed=False, cloth_assets_changed=False,
        source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        limits=('Material study on the unchanged V7 silhouette, including its longer crop hem. '
                'LOD0 geometry is compared directly; weights/morphs/cloth are preserved by '
                'asset duplication, not independently serialized here. Native visual, '
                'shader, voice/motion and transformation/cloth validation remain required.'))
    destination = ROOT/'unreal/AuraBody/Saved/Aura/stealth-garment-detail-V8.json'
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(report,indent=2),encoding='utf-8')
    u.log('AURA_GARMENT_DETAIL_V8_BUILT: '+json.dumps(report))


if __name__ == '__main__':
    main()
