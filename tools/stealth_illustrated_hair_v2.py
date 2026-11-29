"""Original split-clump Hair V11 study for the illustrated Stealth Striker.

The previous hair author remains unchanged. Material 0 is the same fitted scalp;
UV.y remains root-to-tip on every full-length lock, including companion spikes.
"""
import math

import unreal as u

from tools.unreal_build_stealth_face_hair import HairGeometry, add, sub, mul, unit, cross, scalp

DEST = '/Game/Aura/Appearance'


class SplitLocks(HairGeometry):
    def lock(self, path, width, material=1, thickness=.34):
        points, triangles, uv = [], [], []
        sections = 12
        seed = path[0][0]*.43+path[-1][2]*.31+path[-1][1]*.19
        for row, center in enumerate(path):
            t = row/(len(path)-1)
            tangent = unit(sub(path[min(row+1,len(path)-1)],path[max(0,row-1)]))
            outward = unit((center[0]/64,(center[1]-1.8)/90,(center[2]-162.4)/144))
            across = unit(cross(tangent,outward))
            outward = unit(cross(across,tangent))
            roll = (.12+.20*math.sin(seed))*math.sin(math.pi*t)
            wide = add(mul(across,math.cos(roll)),mul(outward,math.sin(roll)))
            deep = add(mul(outward,math.cos(roll)),mul(across,-math.sin(roll)))
            # Unequal shoulders and a late accelerating taper break the smooth
            # ribbon edges. Tiny lengthwise channels support the painted streaks.
            profile = max(.005,(1-t)**.57)*(.82+.37*math.sin(math.pi*t))
            profile *= 1+.075*math.sin(seed+t*8)*math.sin(math.pi*t)
            radius = width*.5*profile
            center = add(center,mul(wide,.10*math.sin(seed+t*7)*math.sin(math.pi*t)**2))
            for j in range(sections):
                angle = j*2*math.pi/sections
                side = math.cos(angle)
                ridge = math.copysign(abs(math.sin(angle))**.72,math.sin(angle))
                groove = 1-.12*math.sin(angle*3+seed*.3)**2*math.sin(math.pi*t)
                points.append(add(center,add(mul(wide,radius*side),
                                              mul(deep,radius*thickness*ridge*groove))))
                uv.append((j/sections,t))
            if row:
                for j in range(sections):
                    a=(row-1)*sections+j; b=(row-1)*sections+(j+1)%sections
                    c=row*sections+j; d=row*sections+(j+1)%sections
                    triangles.extend(((a,c,b),(b,c,d)))
        self.append(points,triangles,uv,material)
        self.locks += 1

    def clump(self, controls, width, material=2, depth=.34, split=0):
        path=[]
        for i in range(25):
            t=i/24
            weights=((1-t)**3,3*(1-t)**2*t,3*(1-t)*t*t,t**3)
            path.append(tuple(sum(p[k]*w for p,w in zip(controls,weights)) for k in range(3)))
        self.lock(path,width,material,depth)
        if split:
            # Companion roots extend back to the same scalp region. Starting a
            # separate lock halfway down would pin it against a moving parent.
            companion=[]
            for i,center in enumerate(path):
                t=i/(len(path)-1)
                tangent=unit(sub(path[min(i+1,len(path)-1)],path[max(0,i-1)]))
                outward=unit((center[0]/64,(center[1]-1.8)/90,(center[2]-162.4)/144))
                across=unit(cross(tangent,outward))
                lateral=split*width*(.08+.12*math.sin(math.pi*t)+.22*t**4)
                lift=.08+.14*math.sin(math.pi*t)
                # The unequal final sweep separates its tip from the main point.
                companion.append(add(add(center,mul(across,lateral)),add(mul(outward,lift),
                    mul(tangent,-.65*t**4))))
            self.lock(companion,width*.35,material,depth*.86)


def hair_geometry():
    geo=SplitLocks()
    points=[]; triangles=[]; uv=[]
    rows,columns=18,64
    for row in range(rows):
        for j in range(columns):
            phi=j*2*math.pi/columns
            front=max(0,math.cos(phi))
            end=2.06-1.12*front**2
            theta=.015+row/(rows-1)*(end-.015)
            points.append(scalp(theta,phi)); uv.append((j/columns,.2*row/(rows-1)))
            if row:
                a=(row-1)*columns+j; b=(row-1)*columns+(j+1)%columns
                c=row*columns+j; d=row*columns+(j+1)%columns
                triangles.extend(((a,b,c),(b,d,c)))
    geo.append(points,triangles,uv,0)

    # Preserve full rear coverage while staggering the ends more strongly.
    # Lower layers project forward at the sides so violet reads as a mass,
    # rather than only a row of fine purple points beyond a dark cap.
    for layer in range(3):
        for j in range(11):
            phi=math.radians(72+j*216/10)+.105*math.sin(j*2.1+layer*.9)
            first=.32+layer*.30
            end=1.52+layer*.25+.16*math.sin(j*1.7+layer*1.8)
            path=[]
            for i in range(25):
                t=i/24
                angle=phi+(.17+.10*math.sin(j*2.3))*math.sin(math.pi*t)
                lift=.28+.66*math.sin(math.pi*t)+(1.05+.58*math.cos(j*1.9)**2)*t**5
                p=scalp(first+(end-first)*t,angle,lift)
                path.append((p[0],p[1],p[2]+(.45+1.35*math.sin(j*1.8+layer))*t**5))
            geo.lock(path,3.65+.48*math.cos(j*2.3)-layer*.10,
                     2 if layer==0 else 1,.36 if layer==0 else .33)

    # Shorter unequal dark clumps sweep across the brow instead of continuing
    # as long glossy blades down the middle of the face.
    for controls,width,split in [
        ([(5,1,173.6),(2.8,6,178.4),(-7,11.3,175.6),(-12,8.7,169.3)],3.9,1),
        ([(4.5,3.3,173.2),(2,10,176.2),(-5.4,13.1,170),(-7.7,12.1,163.6)],3.9,-1),
        ([(2.8,3.5,174),(-1.2,10.2,174.8),(-7.5,11.9,168.8),(-11.8,9.3,165.8)],3.7,1),
        ([(5.5,4,172),(3.1,10.2,174),(.5,13.1,168.4),(-4.1,12.3,163.3)],2.8,-1),
        ([(1,2.6,174),(-4.4,8.8,174.5),(-10,11.4,171),(-13.2,8.8,167.2)],3.3,1),
        ([(-.3,-.6,174),(-5.6,5.8,176.4),(-10.8,8.4,173.5),(-14.1,6.4,171)],3.4,0),
    ]:
        geo.clump(controls,width,2,.32,split)

    # Broken parting and split crown edges soften the helmet-like top outline.
    for controls,width,split in [
        ([(3.3,.5,173.8),(.6,2.7,178.5),(-4.4,2.8,178.5),(-8.2,.4,175.6)],3.7,-1),
        ([(2.8,-1.2,173.7),(.5,-2.8,178.2),(-4.9,-4,178.2),(-7.5,-5.6,175.2)],3.3,1),
        ([(4.4,-2.7,172.8),(7.3,-3.4,176.7),(10.9,-4.1,176.2),(12.6,-4.7,173.8)],3.2,1),
        ([(4.2,.9,173.3),(7.7,2.1,175.6),(10.8,3,174.2),(13.6,1.9,173.6)],3.4,-1),
    ]:
        geo.clump(controls,width,2,.36,split)

    for controls,width,material,split in [
        ([(5.4,2.4,172),(8.8,6.5,172.3),(9.1,7.5,167.6),(13,4.4,168.8)],3.5,2,1),
        ([(6.4,0,169),(10,3.6,171),(10.4,4.9,165),(13.2,1.5,165.7)],3.4,2,-1),
        ([(6.7,-1.8,167),(10,-.5,167),(11,2.8,161.5),(13,.2,162.8)],3.4,1,1),
        ([(-6.4,2.7,169),(-10.4,7.3,169.8),(-10.9,9.4,162.7),(-13.5,7.3,163.2)],3.4,2,-1),
        ([(-7.6,1.2,166.6),(-10.8,5.5,165.8),(-9.5,8.2,157.6),(-12,6.2,157.1)],3.6,1,1),
        ([(-7.5,-.3,164.2),(-11.4,2.4,162.5),(-10,5.2,155.4),(-12.6,2.8,155.9)],3.3,1,-1),
        ([(-6.8,-2.4,162.7),(-9.8,.2,160),(-8.5,3,153.9),(-10.8,.6,154.3)],3.0,1,0),
        ([(7.6,.2,165.3),(11,2.5,164.1),(9.7,4.4,158.4),(12.2,1.8,159.8)],3.5,1,1),
        ([(7.1,-2,163.7),(10.3,.3,161.8),(9.1,2.7,156.6),(11.8,.3,157.6)],3.2,1,-1),
        # Forward violet layers sit outside the cheek, below the dark fringe.
        ([(-7.5,3.3,165.8),(-10.3,7.3,165),(-9.7,8.5,158.8),(-11.6,6.8,157.7)],2.35,1,1),
        ([(7.6,2.5,165.9),(10.3,5.6,165),(9.5,7,160.1),(12.1,4.8,160.3)],2.5,1,-1),
    ]:
        geo.clump(controls,width,material,.32,split)

    for controls,width in [
        ([(-7.4,5.5,170),(-10.8,8.2,170.2),(-12.5,8.5,166.2),(-14.5,6.9,166.9)],1.15),
        ([(-8,2.2,163.1),(-10.5,5.4,161.7),(-11.6,6.1,158),(-14.1,4.9,159)],1.3),
        ([(8.8,1.2,168.3),(11.8,3.2,168.7),(12.5,3.1,166.1),(14.6,1.4,166.8)],1.1),
        ([(8.5,-.9,163),(11.1,.5,161.9),(11.8,1.2,159.7),(13.7,-.3,160.8)],1.2),
    ]:
        geo.clump(controls,width,1,.28)
    return geo


def _material(name, tip, dye_start, highlight):
    path=f'{DEST}/M_{name}'
    if u.EditorAssetLibrary.does_asset_exist(path):
        return u.load_asset(path)
    lib=u.MaterialEditingLibrary
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_'+name,DEST,u.Material,u.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('Could not create split-clump hair material: '+path)
    uv=lib.create_material_expression(mat,u.MaterialExpressionTextureCoordinate)
    color=lib.create_material_expression(mat,u.MaterialExpressionCustom)
    entry=u.CustomInput();entry.set_editor_property('input_name','UV')
    color.set_editor_property('inputs',[entry])
    color.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    color.set_editor_property('code',f'''
float t=saturate(UV.y);
float dye=smoothstep({dye_start},.96,t);
float3 base=lerp(float3(.006,.0045,.011),float3({tip[0]},{tip[1]},{tip[2]}),dye);
// Broken tapered streaks replace the smooth wide specular-looking band.
float face=pow(abs(sin(6.283185*UV.x)),3);
float phase=18.84956*UV.x+.42*sin(t*6.0);
float broad=pow(saturate(.5+.5*cos(phase)),6);
float fine=pow(saturate(.5+.5*cos(81.68141*UV.x+.6*sin(t*8.0))),14);
fine*=1-saturate(fwidth(UV.x)*50);
float taper=smoothstep(.08,.23,t)*(1-smoothstep(.66,.94,t));
float breakage=.6+.4*pow(saturate(.5+.5*sin(t*17+UV.x*8)),2);
float accent=face*taper*breakage*(broad*.76+fine*.24);
float groove=face*taper*(1-broad)*.13;
return base*(1-groove)+float3(.050,.041,.068)*accent*{highlight};
''')
    if not lib.connect_material_expressions(uv,'',color,'UV'):
        raise RuntimeError('Could not connect split-clump hair coordinates')
    if not lib.connect_material_property(color,'',u.MaterialProperty.MP_BASE_COLOR):
        raise RuntimeError('Could not connect split-clump hair color')
    for value,prop in ((.67,u.MaterialProperty.MP_ROUGHNESS),(.10,u.MaterialProperty.MP_SPECULAR)):
        node=lib.create_material_expression(mat,u.MaterialExpressionConstant);node.r=value
        lib.connect_material_property(node,'',prop)
    mat.set_editor_property('two_sided',True)
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):
        raise RuntimeError('Could not save split-clump hair material: '+path)
    return mat


def hair_materials():
    return [_material('StealthIllustratedScalp_V11',(.012,.009,.022),.95,.08),
            _material('StealthIllustratedViolet_V11',(.38,.047,.66),.20,.84),
            _material('StealthIllustratedFringe_V11',(.095,.018,.18),.74,1.0)]
