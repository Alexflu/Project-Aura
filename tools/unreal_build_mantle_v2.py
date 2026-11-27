"""Author the subdivided Violet Mantle study for continuous runtime deformation.

Run in Unreal Python with GeometryScripting. V1 assets remain untouched.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import unreal_build_mantle as common
DEST = '/Game/Aura/Wardrobe/MantleV2'
common.DEST = DEST


class Geometry:
    def __init__(self, pivot):
        self.pivot = pivot
        self.parts = {}

    def grid(self, rows, material=0, edge=False, us=None, vs=None):
        us = us or [i/(len(rows[0])-1) for i in range(len(rows[0]))]
        vs = vs or [i/(len(rows)-1) for i in range(len(rows))]
        for r in range(len(rows)-1):
            for c in range(len(rows[0])-1):
                slot = 2 if edge and c in (0, len(rows[0])-2) else material
                vertices, uv, triangles, lookup = self.parts.setdefault(slot, ([],[],[],{}))
                indices = []
                for row,col in ((r,c),(r,c+1),(r+1,c+1),(r+1,c)):
                    p = tuple(v-a for v,a in zip(rows[row][col], self.pivot))
                    coord = (us[col],vs[row])
                    key = tuple(round(v,5) for v in p+coord)
                    if key not in lookup:
                        lookup[key] = len(vertices); vertices.append(p); uv.append(coord)
                    indices.append(lookup[key])
                a,b,c,d = indices
                triangles.extend(((a,b,c),(a,c,d)))

    def save(self, name, materials):
        path = f'{DEST}/SM_{name}'
        if u.EditorAssetLibrary.does_asset_exist(path):
            raise RuntimeError('Preserving existing study: '+path)
        dm = u.DynamicMesh()
        for slot,(vertices,uv,triangles,_) in sorted(self.parts.items()):
            buffers = u.GeometryScriptSimpleMeshBuffers()
            buffers.vertices = [u.Vector(*p) for p in vertices]
            buffers.triangles = [u.IntVector(*t) for t in triangles]
            buffers.uv0 = [u.Vector2D(*p) for p in uv]
            u.GeometryScript_MeshEdits.append_buffers_to_mesh(dm,buffers,slot,True)
        u.GeometryScript_Normals.set_per_vertex_normals(dm)
        options = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        options.enable_recompute_normals = False
        options.enable_collision = False
        asset,result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,path,options)
        if not asset or result != u.GeometryScriptOutcomePins.SUCCESS:
            raise RuntimeError('Could not create '+path)
        asset.set_editor_property('allow_cpu_access',True)
        asset.set_editor_property('static_materials',[u.StaticMaterial(material_interface=m,material_slot_name=f'Mantle{i}') for i,m in enumerate(materials)])
        if not u.EditorAssetLibrary.save_loaded_asset(asset): raise RuntimeError('Could not save '+path)
        return dict(asset=path,vertices=sum(len(p[0]) for p in self.parts.values()),triangles=sum(len(p[2]) for p in self.parts.values()))


def arc(rx,ry,z,start=48,end=312,count=40):
    return [(rx*math.sin(math.radians(start+(end-start)*i/count)),
             ry*math.cos(math.radians(start+(end-start)*i/count)),z) for i in range(count+1)]


def main():
    names = ['Back','Collar','ShoulderL','ShoulderR','Waist','TailL','TailR','Ribbon']
    if any(u.EditorAssetLibrary.does_asset_exist(f'{DEST}/SM_{n}') for n in names):
        raise RuntimeError('Preserving existing V2 meshes; use a new version to iterate.')
    materials = [common.material('Fabric',(.006,.003,.012)),common.material('Armor',(.015,.007,.028)),
                 common.material('VioletPiping',(.16,.008,.32),(.16,.004,.4)),
                 common.material('Ribbon',(.18,.007,.5),(.18,.007,.5),True),
                 common.material('Inset',(.038,.008,.075))]
    # Restrained highlights keep the dark fabric and violet lapels readable.
    for index,mat in enumerate(materials):
        spec=u.MaterialEditingLibrary.create_material_expression(mat,u.MaterialExpressionConstant)
        spec.r=.2 if index==1 else .08
        u.MaterialEditingLibrary.connect_material_property(spec,'',u.MaterialProperty.MP_SPECULAR)
        u.MaterialEditingLibrary.recompile_material(mat)
        if not u.EditorAssetLibrary.save_loaded_asset(mat): raise RuntimeError('Could not save mantle finish')
    meshes=[]
    back=Geometry((0,-8,123))
    back.grid([arc(18-4*t,12+math.sin(t*math.pi),136-25*t,72,288) for t in [i/12 for i in range(13)]],edge=True)
    # Two tapered violet lapels make the mantle readable from the front too.
    for side in (-1,1):
        rows=[]
        for i in range(13):
            t=i/12; x=side*(7+8*t); z=143-28*t
            rows.append([(x,10+3*math.sin(t*math.pi),z),(x+side*(2.1*(1-t)+.3),10.5+3*math.sin(t*math.pi),z+.4)])
        back.grid(rows,4)
    meshes.append(back.save('Back',materials))
    collar=Geometry((0,-4,137))
    collar.grid([arc(6.8+2.5*t,8+1.2*t,138+9*t,57,303) for t in [i/8 for i in range(9)]],1,True)
    collar.grid([arc(9.2,9.15,146.5,57,303),arc(9.3,9.2,147,57,303)],2,vs=[.94,1])
    meshes.append(collar.save('Collar',materials))
    for side,name in ((1,'L'),(-1,'R')):
        shoulder=Geometry((side*20,0,132))
        for layer in range(2):
            rows=[]
            for i in range(13):
                t=i/12; x=15+layer*4+16*t
                width=(10-layer)*(1-t*.65)
                rows.append([(side*x,3+width*(2*j/12-1),141-layer*3-7*t+2.5*math.sin(t*math.pi)-5*(2*j/12-1)**2) for j in range(13)])
            shoulder.grid(rows,1,True)
            shoulder.grid([[(x,y,z-.55) for x,y,z in rows[-1]],rows[-1]],2,vs=[1,1])
        meshes.append(shoulder.save('Shoulder'+name,materials))
    waist=Geometry((0,0,97))
    waist.grid([arc(15.5+1.6*t,11.3+.7*t,100-5*t,0,360) for t in [i/6 for i in range(7)]],1)
    waist.grid([arc(15.7,11.5,99.6,0,360),arc(15.9,11.65,99,0,360)],2,vs=[.08,.2])
    meshes.append(waist.save('Waist',materials))
    us=[0,.012]+[.035+.93*i/30 for i in range(31)]+[.988,1]
    for side,name in ((1,'L'),(-1,'R')):
        tail=Geometry((side*12,-5,98))
        rows=[]
        for i in range(25):
            v=i/24; radius=18+20*v**.85
            row=[]
            for t in us:
                angle=math.radians(49+124*t)
                length=70-19*(1-t)-5*math.sin(t*math.pi)
                pleat=.55*math.sin(t*math.pi*4)*v
                row.append((side*(radius+pleat)*math.sin(angle),.7*(radius+pleat)*math.cos(angle)-2,98-length*v))
            rows.append(row)
        tail.grid(rows,edge=True,us=us)
        # Continuous narrow hem, with the same deformation coordinates as cloth.
        tail.grid([[(x,y-.04,z+.45) for x,y,z in rows[-1]],rows[-1]],2,us=us,vs=[.993,1])
        meshes.append(tail.save('Tail'+name,materials))
    ribbon=Geometry((0,0,0))
    rows=[[],[]]
    for i in range(81):
        t=i/80; a=math.radians(300*t); width=.025+1.1*math.sin(math.pi*t)**1.2
        for r,sign in enumerate((-1,1)):
            rows[r].append((38*math.cos(a),28*math.sin(a),17*(t-.5)+sign*width))
    ribbon.grid(rows,3)
    meshes.append(ribbon.save('Ribbon',materials))
    report=dict(meshes=meshes,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                provenance='Original procedural geometry; V1 preserved. Shared vertices and root-to-hem UV coordinates for native deformation.',
                limits='Authored continuous deformation and secondary flutter; no collision-based cloth simulation.')
    (ROOT/'unreal/AuraBody/Saved/Aura/mantle-V2.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_MANTLE_V2_BUILT: '+json.dumps(report))


if __name__=='__main__': main()
