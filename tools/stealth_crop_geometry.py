"""Pure geometry decisions for Aura's shorter Stealth Striker crop.

All dimensions are the fitted body's rest-space centimeters. No Unreal import
is needed to check the garment coverage and closed strap solids.
"""

import math


HEM = 116.0
BAND_TOP = 118.0


def surface_material(x, y, z):
    """V6 coverage with only the crop's lower edge raised from 110.5 to 116."""
    ax = abs(x)
    width = 18 if z < 129 else max(6,18-(z-129))
    if HEM < z < 144.2 and ax < width:
        if y > 3 and abs(ax-(8.5+(z-117)*.16)) < .35 and z < 132:
            return 3
        return 1
    if ax < 24 and 77.5 < z < 100:
        return 2 if z > 96.5 else 1
    if ax < 24 and 32 < z < 71.5:
        if 68.8 < z < 71.5 or 63.8 < z < 65.8:
            return 2
        if y > 3 and abs(ax-14.8) < .32:
            return 3
        return 1
    if ax < 24 and 71.5 <= z <= 78 and ax > 16 and y > 1:
        return 2
    if 39.5 < ax < 46.6 and 91 < z < 113:
        return 2
    return 0


def is_old_hem_triangle(points, material):
    """Select only the V6/V8 lower crop belt and its one small buckle."""
    return material in (2,4) and all(
        108.65 <= p[2] <= 111.35 and abs(p[0]) < 20 for p in points)


def closed_strip(path, width, thickness):
    """Closed rectangular strip along a descending front-of-body path."""
    if len(path) < 2 or width <= 0 or thickness <= 0:
        raise ValueError('A strap requires a path and positive dimensions')
    vertices = []
    triangles = []
    for x,y,z in path:
        vertices.extend(((x-width/2,y-thickness/2,z),
                         (x+width/2,y-thickness/2,z),
                         (x+width/2,y+thickness/2,z),
                         (x-width/2,y+thickness/2,z)))
    # End caps plus all four sides; no cutout can expose a missing back face.
    triangles.extend(((0,1,2),(0,2,3)))
    for i in range(len(path)-1):
        a,b = 4*i,4*(i+1)
        for side in range(4):
            following = (side+1)%4
            triangles.extend(((a+side,b+side,a+following),
                              (a+following,b+side,b+following)))
    a = 4*(len(path)-1)
    triangles.extend(((a,a+2,a+1),(a,a+3,a+2)))
    return vertices,triangles


def strap_path(side, front_y):
    """Two slightly unequal hanging tails, fitted outside the actual abdomen."""
    if side not in (-1,1):
        raise ValueError('Use a left or right strap')
    end = 108.2 if side < 0 else 107.6
    result = []
    for i in range(9):
        t = i/8
        x = side*(10.6+.30*t*t)
        z = BAND_TOP-.25+(end-(BAND_TOP-.25))*t
        result.append((x,front_y(x,z)+.85+.55*t*t,z))
    return result


def resample_closed(points, count=64):
    """Uniformly sample a closed cross section for one narrow hem cord."""
    if len(points) < 3 or count < 3:
        raise ValueError('Need a closed section with at least three samples')
    lengths = [math.dist(a,b) for a,b in zip(points,points[1:]+points[:1])]
    total = sum(lengths)
    if total <= 0:
        raise ValueError('Empty cross section')
    result = []
    edge = 0
    offset = 0.0
    for i in range(count):
        distance = i*total/count
        while edge < len(points)-1 and offset+lengths[edge] < distance:
            offset += lengths[edge]
            edge += 1
        t = (distance-offset)/max(lengths[edge],1e-9)
        a,b = points[edge],points[(edge+1)%len(points)]
        result.append(tuple(v+(w-v)*t for v,w in zip(a,b)))
    return result
