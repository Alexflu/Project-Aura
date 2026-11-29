"""Original clumped hair study following Aura's illustrated Stealth Striker head.

The scalp is material 0; other sections retain root-to-tip UV.y for the existing
bounded hair dynamics. All coordinates use the assembled face's rest frame.
"""
import math

import unreal as u

from tools.unreal_build_stealth_face_hair import HairGeometry, add, sub, mul, unit, cross, scalp

DEST = '/Game/Aura/Appearance'


class IllustratedLocks(HairGeometry):
    """Broad curved clumps with unequal ridges, taper and split silhouette ends."""
    def lock(self, path, width, material=1, thickness=.37):
        points, triangles, uv = [], [], []
        sections = 12
        seed = path[0][0]*.43+path[-1][2]*.31+path[-1][1]*.19
        for row, center in enumerate(path):
            t = row/(len(path)-1)
            tangent = unit(sub(path[min(row+1,len(path)-1)],path[max(0,row-1)]))
            outward = unit((center[0]/64,(center[1]-1.8)/90,(center[2]-162.4)/144))
            across = unit(cross(tangent,outward))
            outward = unit(cross(across,tangent))
            # A gentle twist exposes alternating clump faces. The broad root
            # overlaps the cap; taper accelerates into a sharp, curved end.
            roll = (.18+.22*math.sin(seed))*math.sin(math.pi*t)
            wide = add(mul(across,math.cos(roll)),mul(outward,math.sin(roll)))
            deep = add(mul(outward,math.cos(roll)),mul(across,-math.sin(roll)))
            profile = max(.005,(1-t)**.57)*(.80+.40*math.sin(math.pi*t))
            profile *= 1+.08*math.sin(seed+t*5)*math.sin(math.pi*t)
            radius = width*.5*profile
            for j in range(sections):
                angle = j*2*math.pi/sections
                side = math.cos(angle)
                ridge = math.copysign(abs(math.sin(angle))**.72,math.sin(angle))
                points.append(add(center,add(mul(wide,radius*side),
                                              mul(deep,radius*thickness*ridge))))
                uv.append((j/sections,t))
            if row:
                for j in range(sections):
                    a=(row-1)*sections+j; b=(row-1)*sections+(j+1)%sections
                    c=row*sections+j; d=row*sections+(j+1)%sections
                    triangles.extend(((a,c,b),(b,c,d)))
        self.append(points,triangles,uv,material)
        self.locks += 1

    def clump(self, controls, width, material=2, depth=.37):
        path=[]
        for i in range(25):
            t=i/24
            weights=((1-t)**3,3*(1-t)**2*t,3*(1-t)*t*t,t**3)
            path.append(tuple(sum(p[k]*w for p,w in zip(controls,weights)) for k in range(3)))
        self.lock(path,width,material,depth)


def hair_geometry():
    geo=IllustratedLocks()
    # Preserve the fitted open-face cap. A continuous base avoids dark gaps
    # while allowing larger clumps instead of repeated narrow fringe strips.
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

    # Interlocking back volume: unequal partings and lifted tips, with lower
    # rows showing violet. The top row is dark like the approved illustration.
    for layer in range(3):
        for j in range(11):
            phi=math.radians(72+j*216/10)+.095*math.sin(j*2.1+layer*.9)
            first=.32+layer*.30
            end=1.52+layer*.25+.13*math.sin(j*1.7+layer*1.8)
            path=[]
            for i in range(25):
                t=i/24
                angle=phi+(.15+.09*math.sin(j*2.3))*math.sin(math.pi*t)
                lift=.28+.72*math.sin(math.pi*t)+(1.0+.55*math.cos(j*1.9)**2)*t**5
                p=scalp(first+(end-first)*t,angle,lift)
                path.append((p[0],p[1],p[2]+(.5+1.2*math.sin(j*1.8+layer))*t**5))
            geo.lock(path,3.75+.48*math.cos(j*2.3)-layer*.13,
                     2 if layer==0 else 1, .43 if layer==0 else .36)

    # Broad dark fringe swept from the exposed tattoo-side part. The ends do
    # not form a parallel curtain: each turns across or away from its neighbor.
    for controls,width in [
        ([(5,1,173.6),(2.8,6,179),(-7,11.5,177),(-12,8.9,169)],4.4),
        ([(4.5,3.3,173.2),(2,10,177),(-5,13.4,171),(-7.2,12.5,162.3)],4.7),
        ([(2.8,3.5,174),(-1,10.3,175),(-7.6,12,168),(-11.8,9.3,165.2)],4.0),
        ([(5.5,4,172),(4,10.4,174),(.7,13.4,167.4),(-2.7,12.6,161.4)],3.1),
        ([(1,2.6,174),(-4.4,8.8,174.7),(-10,11.6,171),(-13.2,8.8,166.9)],3.5),
        ([(-.3,-.6,174),(-5.6,5.8,177),(-10.8,8.4,173.5),(-14.1,6.4,171)],3.6),
    ]:
        geo.clump(controls,width,2,.38)

    # Taller broken arcs give the crown lift and a visible part instead of
    # small flat spokes around the top of the skull.
    for controls,width in [
        ([(3.3,.5,173.8),(.6,2.7,179.2),(-4.4,2.8,179.4),(-8.2,.4,176.1)],4.2),
        ([(2.8,-1.2,173.7),(.5,-2.8,178.8),(-4.9,-4.0,179),(-7.5,-5.6,175.2)],3.6),
        ([(4.4,-2.7,172.8),(7.3,-3.4,177.5),(10.9,-4.1,176.7),(12.6,-4.7,173.5)],3.5),
        ([(4.2,.9,173.3),(7.7,2.1,176),(10.8,3.0,174.2),(13.6,1.9,173.6)],3.7),
    ]:
        geo.clump(controls,width,2,.43)

    # The exposed temple has shorter clumps turning behind the ear. The other
    # side retains longer cheek framing locks; this asymmetry is intentional.
    for controls,width,material in [
        ([(5.4,2.4,172),(8.8,6.5,172.3),(9.1,7.5,167.6),(13,4.4,168.8)],3.9,2),
        ([(6.4,0,169),(10,3.6,171),(10.4,4.9,165),(13.2,1.5,165.7)],3.6,2),
        ([(6.7,-1.8,167),(10,-.5,167),(11,2.8,161.5),(13,.2,162.8)],3.2,1),
        ([(-6.4,2.7,169),(-10.4,7.3,169.8),(-10.9,9.4,162.7),(-13.5,7.3,163.2)],3.7,2),
        ([(-7.6,1.2,166.6),(-10.8,5.5,165.8),(-9.5,8.2,157.6),(-12,6.2,157.1)],3.4,1),
        ([(-7.5,-.3,164.2),(-11.4,2.4,162.5),(-10,5.2,155.4),(-12.6,2.8,155.9)],3.1,1),
        ([(-6.8,-2.4,162.7),(-9.8,.2,160),(-8.5,3,153.9),(-10.8,.6,154.3)],2.8,1),
        ([(7.6,.2,165.3),(11,2.5,164.1),(9.7,4.4,158.4),(12.2,1.8,159.8)],3.3,1),
        ([(7.1,-2.0,163.7),(10.3,.3,161.8),(9.1,2.7,156.6),(11.8,.3,157.6)],2.9,1),
    ]:
        geo.clump(controls,width,material,.35)

    # Small split ends occur only on the outside silhouette, avoiding the
    # repeated fine strips across the eyes in earlier studies.
    for controls,width in [
        ([(-7.4,5.5,170),(-10.8,8.2,170.2),(-12.5,8.5,166.2),(-14.5,6.9,166.9)],1.15),
        ([(-8,2.2,163.1),(-10.5,5.4,161.7),(-11.6,6.1,158),(-14.1,4.9,159)],1.3),
        ([(8.8,1.2,168.3),(11.8,3.2,168.7),(12.5,3.1,166.1),(14.6,1.4,166.8)],1.1),
        ([(8.5,-.9,163),(11.1,.5,161.9),(11.8,1.2,159.7),(13.7,-.3,160.8)],1.2),
    ]:
        geo.clump(controls,width,1,.31)
    return geo


def _material(name, tip, dye_start, highlight):
    path=f'{DEST}/M_{name}'
    if u.EditorAssetLibrary.does_asset_exist(path):
        return u.load_asset(path)
    lib=u.MaterialEditingLibrary
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_'+name,DEST,u.Material,u.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError('Could not create illustrated hair material: '+path)
    uv=lib.create_material_expression(mat,u.MaterialExpressionTextureCoordinate)
    color=lib.create_material_expression(mat,u.MaterialExpressionCustom)
    entry=u.CustomInput(); entry.set_editor_property('input_name','UV')
    color.set_editor_property('inputs',[entry])
    color.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    color.set_editor_property('code',f'''
float t=saturate(UV.y);
float dye=smoothstep({dye_start},.98,t);
float3 base=lerp(float3(.007,.005,.013),float3({tip[0]},{tip[1]},{tip[2]}),dye);
// A shaped cool highlight describes each clump's broad plane. Several finer
// broken streaks share its direction instead of painting evenly spaced bars.
float face=pow(abs(sin(6.283185*UV.x)),5);
float sweep=.34+.085*sin(UV.x*6.283185+1.1);
float band=exp(-pow(abs((t-sweep)/.20),4));
float strands=pow(saturate(.5+.5*cos(56.54867*UV.x+.55*sin(t*5))),14);
float broken=smoothstep(.12,.27,t)*(1-smoothstep(.60,.83,t));
float accent=face*(band*.70+strands*broken*.30);
return base+float3(.055,.044,.077)*accent*{highlight};
''')
    if not lib.connect_material_expressions(uv,'',color,'UV'):
        raise RuntimeError('Could not connect illustrated hair coordinates')
    if not lib.connect_material_property(color,'',u.MaterialProperty.MP_BASE_COLOR):
        raise RuntimeError('Could not connect illustrated hair color')
    for value,prop in ((.55,u.MaterialProperty.MP_ROUGHNESS),(.18,u.MaterialProperty.MP_SPECULAR)):
        node=lib.create_material_expression(mat,u.MaterialExpressionConstant); node.r=value
        lib.connect_material_property(node,'',prop)
    mat.set_editor_property('two_sided',True)
    lib.recompile_material(mat)
    if not u.EditorAssetLibrary.save_loaded_asset(mat):
        raise RuntimeError('Could not save illustrated hair material: '+path)
    return mat


def hair_materials():
    return [_material('StealthIllustratedScalp_V10',(.012,.009,.022),.95,.12),
            _material('StealthIllustratedViolet_V10',(.36,.045,.64),.28,.72),
            _material('StealthIllustratedFringe_V10',(.085,.016,.16),.78,1.0)]
