"""Run in UE Editor Python with GeometryScripting enabled.

Build a local fitted Stealth Striker study without changing the assembled assets.
Generated geometry derived from Epic's body retains Epic's license, not repo MIT.
The fitted body/skeleton is preserved; this is not a new face or a cloth sim.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
DEST = '/Game/Aura/Wardrobe/StealthStriker'
REFERENCE = '/Game/Aura/Wardrobe/SK_FittedBodyReference'
BODY = '/Game/MetaHumans/AuraPrototype_Ada/Body/SKM_AuraPrototype_Ada_BodyMesh'
SKIN = '/Game/MetaHumans/AuraPrototype_Ada/Body/Materials/MI_Body_Baked'
VERSION = os.environ.get('AURA_STRIKER_VERSION', 'V4')
if VERSION not in ('V1', 'V2', 'V3', 'V4', 'V5', 'V6'):
    raise ValueError('Use a named local study version')
G = u.GeometryScript_MeshQueries
L = u.GeometryScript_List
E = u.GeometryScript_MeshEdits
M = u.GeometryScript_Materials
B = u.GeometryScript_BoneWeights
A = u.GeometryScript_AssetUtils
N = u.GeometryScript_Normals


def read_mesh(asset):
    dm, result = A.copy_mesh_from_skeletal_mesh(asset, u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
    if result != u.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError('Skeletal source could not be copied')
    return dm


def material(name, color, roughness, metallic=0):
    path = f'{DEST}/M_{name}'
    if u.EditorAssetLibrary.does_asset_exist(path):
        return u.load_asset(path)
    mat = u.AssetToolsHelpers.get_asset_tools().create_asset('M_'+name, DEST, u.Material, u.MaterialFactoryNew())
    mat.set_editor_property('two_sided', True)
    u.MaterialEditingLibrary.set_material_usage(mat, u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    rgb = u.MaterialEditingLibrary.create_material_expression(mat, u.MaterialExpressionConstant3Vector)
    rgb.set_editor_property('constant', u.LinearColor(*color, 1))
    u.MaterialEditingLibrary.connect_material_property(rgb, '', u.MaterialProperty.MP_BASE_COLOR)
    for value, prop in [(roughness,u.MaterialProperty.MP_ROUGHNESS),(metallic,u.MaterialProperty.MP_METALLIC),(.18,u.MaterialProperty.MP_SPECULAR)]:
        node = u.MaterialEditingLibrary.create_material_expression(mat,u.MaterialExpressionConstant)
        node.set_editor_property('r',value)
        u.MaterialEditingLibrary.connect_material_property(node,'',prop)
    u.MaterialEditingLibrary.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):
        raise RuntimeError('Could not save '+path)
    return mat


def exposed_skin(name='M_StrikerSkin'):
    # The assembled body basecolor contains pale default underwear. Replace only
    # those bright texels in a separate shader, preserving the source textures.
    path=f'{DEST}/{name}'
    refined=name == 'M_StrikerSkinV6'
    if u.EditorAssetLibrary.does_asset_exist(path):
        mat=u.load_asset(path)
        if refined:
            return mat
        u.MaterialEditingLibrary.delete_all_material_expressions(mat)
    else:
        mat=u.AssetToolsHelpers.get_asset_tools().create_asset(name,DEST,u.Material,u.MaterialFactoryNew())
    u.MaterialEditingLibrary.set_material_usage(mat,u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    lib=u.MaterialEditingLibrary
    def node(cls):return lib.create_material_expression(mat,cls)
    def const(value):
        result=node(u.MaterialExpressionConstant);result.r=value;return result
    def link(a,output,b,input):
        if not lib.connect_material_expressions(a,output,b,input):
            raise RuntimeError(f'Could not connect {b.get_class().get_name()}.{input}; inputs: {lib.get_material_expression_input_names(b)}')
    tex=node(u.MaterialExpressionTextureSample)
    tex.texture=u.load_asset('/Game/MetaHumans/AuraPrototype_Ada/Body/Baked/T_Body_BC')
    # Neutral grey cloth has virtually no red/blue difference, while the
    # original skin retains its warm chroma even in dark areas and seams.
    subtract=node(u.MaterialExpressionSubtract);link(tex,'R',subtract,'A');link(tex,'B',subtract,'B')
    multiply=node(u.MaterialExpressionMultiply);link(subtract,'',multiply,'A');link(const(40),'',multiply,'B')
    inverse=node(u.MaterialExpressionOneMinus);link(multiply,'',inverse,'')
    mask=node(u.MaterialExpressionSaturate);link(inverse,'',mask,'')
    if refined:
        # The baked undershirt edge also contains warm bright texels that a
        # chroma-only mask misses. Match the clean neck above the armholes.
        pos=node(u.MaterialExpressionPreSkinnedPosition)
        z=node(u.MaterialExpressionComponentMask)
        for channel,value in (('r',False),('g',False),('b',True)):
            z.set_editor_property(channel,value)
        link(pos,'',z,'')
        height=node(u.MaterialExpressionVertexInterpolator);link(z,'',height,'VS')
        above=node(u.MaterialExpressionSubtract);link(height,'',above,'A');link(const(130),'',above,'B')
        fade=node(u.MaterialExpressionMultiply);link(above,'',fade,'A');link(const(.25),'',fade,'B')
        upper=node(u.MaterialExpressionSaturate);link(fade,'',upper,'')
        combined=node(u.MaterialExpressionMax);link(upper,'',combined,'A');link(mask,'',combined,'B')
        mask=combined
    skin=node(u.MaterialExpressionConstant3Vector);skin.constant=u.LinearColor(.105,.04,.025,1)
    blend=node(u.MaterialExpressionLinearInterpolate)
    link(tex,'RGB',blend,'A');link(skin,'',blend,'B');link(mask,'',blend,'Alpha')
    tint=node(u.MaterialExpressionVectorParameter)
    tint.set_editor_property('parameter_name','Basecolor Global Multiply Post-Bake')
    tint.set_editor_property('default_value',u.LinearColor(3.3,4.2,4.8,1) if refined else u.LinearColor(1,1,1,1))
    colored=node(u.MaterialExpressionMultiply)
    link(blend,'',colored,'A');link(tint,'',colored,'B')
    lib.connect_material_property(colored,'',u.MaterialProperty.MP_BASE_COLOR)
    lib.connect_material_property(const(.58),'',u.MaterialProperty.MP_ROUGHNESS)
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):raise RuntimeError('Could not save exposed-skin shader')
    return mat


def save_mesh(dm, skeleton, name, materials):
    path = f'{DEST}/{name}_{VERSION}'
    # A new version is deliberate; never overwrite an artist-edited mesh.
    if u.EditorAssetLibrary.does_asset_exist(path):
        raise RuntimeError(f'Preserving existing study: {path}. Select a new version.')
    options = u.GeometryScriptCreateNewSkeletalMeshAssetOptions()
    options.use_mesh_bone_proportions = True
    options.enable_recompute_normals = False
    options.enable_recompute_tangents = True
    options.materials = {f'Slot{i}':m for i,m in enumerate(materials)}
    mesh, result = u.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(dm,skeleton,path,options)
    if mesh is None or result != u.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError('Failed to build '+path)
    if not u.EditorAssetLibrary.save_loaded_asset(mesh):
        raise RuntimeError('Failed to save '+path)
    return path


def surface(x,y,z):
    ax = abs(x)
    # Halter crop: full chest coverage, sloping armholes, bare shoulders/waist.
    width = 18 if z < 129 else max(6,18-(z-129)*1.0)
    if 110.5 < z < 144.2 and ax < width:
        if y > 3 and abs(ax-(8.5+(z-117)*.16)) < .35 and z < 132:
            return 3
        return 1
    if ax < 24 and 77.5 < z < 100:
        return 2 if z > 96.5 else 1
    if ax < 24 and 32 < z < 71.5:
        if 68.8 < z < 71.5 or 63.8 < z < 65.8:
            return 2
        # Narrow violet outside seams on fitted thigh-highs.
        if y > 3 and abs(ax-14.8) < .32:
            return 3
        return 1
    if ax < 24 and 71.5 <= z <= 78 and ax > 16 and y > 1:
        return 2
    if 39.5 < ax < 46.6 and 91 < z < 113:
        return 2
    return 0


class Geometry:
    def __init__(self):
        self.parts = {}

    def add(self, vertices, triangles, material_id):
        p,t = self.parts.setdefault(material_id, ([],[]))
        start=len(p);p.extend(vertices)
        t.extend(tuple(start+i for i in tri) for tri in triangles)

    def box(self, center, size, material_id):
        x,y,z=center;a,b,c=[v/2 for v in size]
        p=[(x+sx*a,y+sy*b,z+sz*c) for sz in (-1,1) for sy in (-1,1) for sx in (-1,1)]
        # Closed box, consistent outside winding; metal frame uses four boxes.
        t=[(0,2,1),(1,2,3),(4,5,6),(5,7,6),(0,1,4),(1,5,4),
           (2,6,3),(3,6,7),(0,4,2),(2,4,6),(1,3,5),(3,7,5)]
        self.add(p,t,material_id)

    def buckle(self,x,y,z,width,height):
        self.box((x-width/2,y,z),(.45,.65,height),4)
        self.box((x+width/2,y,z),(.45,.65,height),4)
        self.box((x,y,z-height/2),(width,.65,.45),4)
        self.box((x,y,z+height/2),(width,.65,.45),4)
        self.box((x,y+.15,z),(.25,.6,height),4)

    def tube(self, path, radius, material_id, segments=6):
        """Small closed cords/chain links, with a stable frame along each path."""
        vertices=[]; triangles=[]
        def unit(v):
            length=math.sqrt(sum(c*c for c in v))
            return tuple(c/max(length,1e-9) for c in v)
        def cross(a,b):
            return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
        for i,p in enumerate(path):
            before=path[max(0,i-1)]; after=path[min(len(path)-1,i+1)]
            tangent=unit(tuple(a-b for a,b in zip(after,before)))
            reference=(0,1,0) if abs(tangent[1])<.9 else (1,0,0)
            a=unit(cross(tangent,reference)); b=cross(tangent,a)
            for j in range(segments):
                angle=j*2*math.pi/segments
                vertices.append(tuple(p[k]+radius*(a[k]*math.cos(angle)+b[k]*math.sin(angle)) for k in range(3)))
            if i:
                for j in range(segments):
                    v=(i-1)*segments+j; w=(i-1)*segments+(j+1)%segments
                    triangles.extend(((v,w,v+segments),(w,w+segments,v+segments)))
        self.add(vertices,triangles,material_id)

    def loft(self, side, rings, materials, segments=40):
        # Ring tuple: height, center-x, center-y, width-radius, depth-radius.
        for k in range(len(rings)-1):
            p=[]
            for z,x,y,rx,ry in rings[k:k+2]:
                p.extend((side*x+rx*math.cos(i*2*math.pi/segments),
                          y+ry*math.sin(i*2*math.pi/segments),z) for i in range(segments))
            t=[]
            for i in range(segments):
                j=(i+1)%segments
                t.extend([(i,j,segments+i),(j,segments+j,segments+i)])
            self.add(p,t,materials[k])
        z,x,y,rx,ry=rings[0]
        self.add([(side*x,y,z)]+[(side*x+rx*math.cos(i*2*math.pi/segments),y+ry*math.sin(i*2*math.pi/segments),z) for i in range(segments)],
                 [(0,(i+1)%segments+1,i+1) for i in range(segments)],2)

    def build(self, source):
        dm=u.DynamicMesh()
        for mid,(vertices,triangles) in self.parts.items():
            if VERSION in ('V5', 'V6'):
                # Join adjacent loft rings before normals are computed. This
                # removes the broad horizontal shading bands of the first yoke.
                lookup={}; welded=[]; remap=[]
                for point in vertices:
                    key=tuple(round(v,5) for v in point)
                    if key not in lookup:
                        lookup[key]=len(welded); welded.append(point)
                    remap.append(lookup[key])
                vertices=welded
                triangles=[tuple(remap[i] for i in tri) for tri in triangles]
            buf=u.GeometryScriptSimpleMeshBuffers()
            buf.vertices=[u.Vector(*p) for p in vertices]
            buf.triangles=[u.IntVector(*t) for t in triangles]
            buf.uv0=[u.Vector2D(p[0]/25,p[2]/25) for p in vertices]
            E.append_buffers_to_mesh(dm,buf,mid,True)
        N.set_per_vertex_normals(dm)
        B.transfer_bone_weights_from_mesh(source,dm)
        return dm


def main():
    for name in ('SK_StrikerSurface', 'SK_StrikerDetails'):
        if u.EditorAssetLibrary.does_asset_exist(f'{DEST}/{name}_{VERSION}'):
            raise RuntimeError(f'Preserving existing {VERSION} study. Select a new version.')
    ref=u.load_asset(REFERENCE)
    original=u.load_asset(BODY)
    if ref is None:
        # Recovery reads the assembled fitted DNA, not a generic body preset.
        ref=u.AuraAppearanceTools.create_fitted_body_reference()
    if ref is None or original is None:
        raise RuntimeError('Matching full body unavailable; original outfit remains active')
    if not u.EditorAssetLibrary.does_asset_exist(REFERENCE):
        options=u.GeometryScriptCreateNewSkeletalMeshAssetOptions()
        options.use_mesh_bone_proportions=True
        options.materials={'Body':u.load_asset(SKIN)}
        ref,result=u.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(
            read_mesh(ref),original.get_editor_property('skeleton'),REFERENCE,options)
        if ref is None or result != u.GeometryScriptOutcomePins.SUCCESS or not u.EditorAssetLibrary.save_loaded_asset(ref):
            raise RuntimeError('Could not save the complete fitted pose source')
    source=read_mesh(ref)
    dm=read_mesh(ref)
    # Split triangles exactly at the horizontal hems. Painting unsplit body
    # triangles creates sawtooth edges even with a raised band over the top.
    options=u.GeometryScriptMeshPlaneSliceOptions(fill_holes=False,fill_spans=False,gap_width=0)
    for z in (32.5,63.8,65.8,68.8,71.5,77.5,96.5,100,110.5):
        u.GeometryScript_MeshBooleans.apply_mesh_plane_slice(dm,u.Transform(location=u.Vector(0,0,z)),options)
    if VERSION == 'V6':
        for angle in (-45,45):
            u.GeometryScript_MeshBooleans.apply_mesh_plane_slice(dm,
                u.Transform(location=u.Vector(0,0,147),rotation=u.Rotator(pitch=angle)),options)
    u.GeometryScript_MeshRepair.compact_mesh(dm)
    points=L.convert_vector_list_to_array(G.get_all_vertex_positions(dm,False)[1])
    triangles=L.convert_triangle_list_to_array(G.get_all_triangle_indices(dm,False)[1])
    normals=L.convert_vector_list_to_array(N.get_mesh_per_vertex_normals(dm,True)[1])
    if min(p.z for p in points)>1 or max(p.z for p in points)<140:
        raise RuntimeError('Source is a hidden-face-stripped body, not the complete fitted reference')
    skin=(exposed_skin('M_StrikerSkinV6') if VERSION == 'V6' else
          u.load_asset(f'{DEST}/M_StrikerSkin') if VERSION == 'V5' else exposed_skin())
    materials=[skin,material('StrikerFabricV5' if VERSION in ('V5','V6') else 'StrikerFabricMatte',
                            (.006,.004,.012) if VERSION in ('V5','V6') else (.009,.011,.018),.72),
               material('StrikerStraps',(.018,.021,.029),.35),
               material('StrikerViolet',(.20,.018,.42),.32,.25),
               material('StrikerHardware',(.26,.28,.34),.25,.8)]
    ids=[];remove=[]
    for i,t in enumerate(triangles):
        p=[points[j] for j in (t.x,t.y,t.z)]
        x,y,z=[sum(getattr(v,k) for v in p)/3 for k in ('x','y','z')]
        ids.append(surface(x,y,z))
        if z < 32.5:remove.append(i)
    M.set_all_triangle_material_i_ds(dm,L.convert_array_to_index_list(ids),True)
    moved=[]
    for p,n in zip(points,normals):
        mid=surface(p.x,p.y,p.z)
        offset=(0,.24,.55,.30)[mid]
        moved.append(u.Vector(p.x+n.x*offset,p.y+n.y*offset,p.z+n.z*offset))
    E.set_all_mesh_vertex_positions(dm,L.convert_array_to_vector_list(moved))
    E.delete_triangles_from_mesh(dm,L.convert_array_to_index_list(remove),True)
    u.GeometryScript_MeshRepair.compact_mesh(dm)
    N.set_per_vertex_normals(dm)
    B.transfer_bone_weights_from_mesh(source,dm)
    skeleton=original.get_editor_property('skeleton')
    outfit=save_mesh(dm,skeleton,'SK_StrikerSurface',materials)

    detail=Geometry()
    if VERSION == 'V6':
        detail.loft(1,[(145.2,0,-.9,6.7,6),(147.5,0,-.9,6.7,6)],[2])
    else:
        detail.loft(1,[(142,0,-3.6,7.4,8.8),(147,0,-3.6,7.4,8.8)],[1])
    detail.loft(1,[(108.7,0,3.5,14,10),(111.3,0,3.5,14,10)],[2])
    # A sleeveless shoulder yoke bridges the crop to its raised collar. The
    # face mesh includes a separate baked neck/chest surface down to z=134.6;
    # cover that seam without changing face materials or expression textures.
    if VERSION != 'V6':
        detail.loft(1,[(128,0,0,18,14.2),(133,0,-.5,20.2,14.2),
                       (138,0,-2,19.5,14),(143,0,-3.6,14,11),
                       (147,0,-3.6,7.4,8.8)],[1,1,1,1])
    else:
        # Match the separate face/neck surface instead of hiding it beneath a
        # broad rigid bib. Only the lower neck is covered; expression vertices,
        # the original face, its DNA and its material textures are untouched.
        face=read_mesh(u.load_asset('/Game/MetaHumans/AuraPrototype_Ada/Face/SKM_AuraPrototype_Ada_FaceMesh'))
        u.GeometryScript_MeshBooleans.apply_mesh_plane_slice(face,u.Transform(location=u.Vector(0,0,146)),options)
        for angle in (-45,45):
            u.GeometryScript_MeshBooleans.apply_mesh_plane_slice(face,
                u.Transform(location=u.Vector(0,0,147),rotation=u.Rotator(pitch=angle)),options)
        u.GeometryScript_MeshRepair.compact_mesh(face)
        fp=L.convert_vector_list_to_array(G.get_all_vertex_positions(face,False)[1])
        ft=L.convert_triangle_list_to_array(G.get_all_triangle_indices(face,False)[1])
        fn=L.convert_vector_list_to_array(N.get_mesh_per_vertex_normals(face,True)[1])
        for tri in ft:
            ix=(tri.x,tri.y,tri.z)
            if max(fp[i].z for i in ix)>146.01:
                continue
            x,y,z=[sum(getattr(fp[i],k) for i in ix)/3 for k in ('x','y','z')]
            if abs(x)>=max(6,18-(z-129)):
                continue
            detail.add([(fp[i].x+fn[i].x*.4,fp[i].y+fn[i].y*.4,fp[i].z+fn[i].z*.4) for i in ix],[(0,1,2)],1)

        # Put jewelry on the actual front surface. The old fixed depth left
        # several pieces buried inside the chest or the oversized collar.
        fitted=list(points)+list(fp)
        def front_y(x,z):
            near=[p.y for p in fitted if abs(p.x-x)<.8 and abs(p.z-z)<.8]
            if not near:
                near=[p.y for p in sorted(fitted,key=lambda p:(p.x-x)**2+(p.z-z)**2)[:12]]
            return max(near)+.6
        for low,width in ((136,5.5),(128.8,7.1)):
            chain=[]
            for i in range(37):
                t=-1+2*i/36; x=width*t; z=low+(145.4-low)*abs(t)**1.5
                chain.append((x,front_y(x,z),z))
            detail.tube(chain,.11,4)
            for i in range(2,35,3):
                x,y,z=chain[i]
                detail.tube([(x+.23*math.cos(a*math.pi/4),y+.07*math.sin(a*math.pi/4),z+.36*math.sin(a*math.pi/4)) for a in range(9)],.065,4)
        y=front_y(0,126.8)+.25
        detail.add([(0,y,123.8),(-1.1,y-.15,127.2),(0,y+.55,128.7),(1.1,y-.15,127.2),(0,y-.5,127)],
                   [(0,1,2),(0,2,3),(0,4,1),(0,3,4),(1,4,2),(2,4,3)],3)
        detail.tube([(0,y,128.7),(0,front_y(0,130),130)],.13,4)
        # Choker hardware, fitted waist belt and a second under-bust strap.
        detail.buckle(0,5.6,146.2,1.35,1.25)
        detail.loft(1,[(96.4,0,2.4,17.1,12.2),(100,0,2.4,17.1,12.2)],[2])
        detail.buckle(-2,15.4,98.1,4.7,3.1)
        for x in (-11,-7,5,9,13):
            detail.box((x,front_y(x,98.3)+.3,98.3),(.7,.65,4.3),2)
            detail.box((x,front_y(x,98.5)+.7,98.5),(.4,.3,.4),4)
        detail.buckle(8,front_y(8,110.3)+.4,110.3,2.2,1.6)
        for side in (-1,1):
            # A shaped hip flap with a clasp, plus laces over each boot tongue.
            detail.box((side*16.4,10.6,87.5),(4.5,2.5,9),2)
            detail.box((side*16.4,12,90.8),(4.7,.45,2.1),1)
            detail.buckle(side*16.4,12.5,87.9,1.9,2)
            for j in range(6):
                z=14.5+j*2.8
                for sign in (-1,1):
                    x=side*12+sign*2.1
                    detail.tube([(x+.27*math.cos(a*math.pi/4),5.5,z+.27*math.sin(a*math.pi/4)) for a in range(9)],.1,4)
                    if j<5:
                        detail.tube([(x,5.7,z),(side*12-sign*2.1,5.7,z+2.8)],.14,2)
    # Sculpted platform boots, violet welts, substantial cuffs and ankle straps.
    rings=[(.05,15,7.5,7.2,14.6),(3.2,15,7.5,7.2,14.6),
           (3.65,15,7.5,7.28,14.68),(4.05,15,7.5,7.28,14.68),
           (5.1,15,7.3,7,14.2),(8,14.2,5.5,6.4,12),
           (11,12.8,0,5.1,6),(13,12.4,-.5,4.9,5.5),
           (20,12,-1.4,5.8,6),(31,11.9,-1.5,6.3,6.5),
           (33.2,11.7,-1.2,6.65,7),(34,11.7,-1.2,6.65,7)]
    for side in (-1,1):
        detail.loft(side,[(76.7,10.6,3.1,8.7,9.9),(79,10.6,3.1,8.7,9.9)],[2])
        detail.loft(side,[(69,10.5,3,8.2,8.6),(72,10.5,3,8.2,8.6)],[2])
        detail.loft(side,[(63.7,11.5,3.2,7,7.6),(66,11.5,3.2,7,7.6)],[2])
        detail.loft(side,rings,[2,2,3,2,1,1,1,1,1,2,3])
        for z in (17,23.5,29):
            detail.loft(side,[(z-1,12,-1.4,6.25,6.6),(z+1,12,-1.4,6.25,6.6)],[2])
            detail.buckle(side*14.5,5.25,z,2.5,1.8)
        detail.box((side*19.2,2,87),(3.4,6.4,8.5),2)
        detail.box((side*19.4,5.3,88),(2.8,.8,1),3)
        detail.buckle(side*11.9,11.2,70,3.2,2.2)
        detail.buckle(side*11,9.5,65,2.5,1.6)
    if VERSION != 'V6':
        detail.buckle(0,14.1,98.1,4.8,3)
    # Small violet pendant at the sternum, its narrow dark chain above it.
    if VERSION != 'V6':
        detail.box((0,11.8,134),(.22,.25,4),4)
        detail.add([(0,14,128),(-1,13.2,130),(0,14,131.7),(1,13.2,130),(0,12.6,130)],
                   [(0,1,2),(0,2,3),(0,4,1),(0,3,4),(1,4,2),(2,4,3)],3)
    accessories=save_mesh(detail.build(source),skeleton,'SK_StrikerDetails',materials)
    manifest=dict(version=VERSION,source_body=BODY,source_reference=REFERENCE,
        reference_art='aura/assets/approved-direction.png',garments=[outfit,accessories],
        replaces_body_surface=True,source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        provenance='Original procedural outfit study fitted to Epic MetaHuman geometry. Generated body-derived assets remain subject to Epic terms, not repository MIT.',
        limits='Fitted design study, no cloth physics, custom face, tattoos or finished hair mesh. Inspect fit and animation before enabling.')
    if VERSION == 'V6':
        manifest['skin_material']=f'{DEST}/M_StrikerSkinV6'
        manifest['limits']='Fitted skeletal base outfit; loose Mantle physics are a separate runtime layer. Tattoos and final art polish remain unfinished.'
    dest=ROOT/'unreal/AuraBody/Saved/Aura'/f'stealth-striker-{VERSION}.json'
    dest.write_text(json.dumps(manifest,indent=2))
    u.log('AURA_STRIKER_BUILT: '+json.dumps(manifest))


if __name__=='__main__':
    main()
