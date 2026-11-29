"""Small, closed pendant meshes for Aura's V10 crop detail pass.

Coordinates use the fitted body's rest-space centimeters. The previous pendant
occupies this exact sternum region; the chain attachment and lower point stay in
place. Materials and skeleton binding are supplied by the Unreal author.
"""


OUTLINE = ((0.0,128.7),(1.15,127.1),(0.0,123.8),(-1.15,127.1))
CENTER_Z = 126.85


def is_old_pendant(points, material):
    return material == 3 and all(
        abs(x) <= 1.101 and 123.79 <= z <= 128.71 and y > 5
        for x,y,z in points)


def pendant_geometry(base_y):
    """Four bevels around a raised four-facet crown, with a closed back."""
    vertices = [(x,base_y+.03,z) for x,z in OUTLINE]
    vertices += [(x*.76,base_y+.42,CENTER_Z+(z-CENTER_Z)*.76) for x,z in OUTLINE]
    vertices += [(0,base_y+.60,126.95),(0,base_y-.18,CENTER_Z)]
    triangles = []
    for i in range(4):
        j = (i+1)%4
        triangles.extend(((i,j,4+i),(j,4+j,4+i),(4+i,4+j,8),(i,9,j)))
    return vertices,triangles


def setting_geometry(base_y):
    """A thin closed metal rim around the original kite, not a large bezel."""
    vertices = []
    for y in (base_y+.08,base_y-.045):
        for scale in (1.035,.985):
            vertices.extend((x*scale,y,CENTER_Z+(z-CENTER_Z)*scale) for x,z in OUTLINE)
    triangles = []
    for i in range(4):
        j = (i+1)%4
        # Front ring, back ring, outer wall and inner wall, with outward winding.
        triangles.extend(((i,j,4+i),(j,4+j,4+i),
                          (8+i,12+i,8+j),(8+j,12+i,12+j),
                          (i,8+i,j),(j,8+i,8+j),
                          (4+i,4+j,12+i),(4+j,12+j,12+i)))
    return vertices,triangles
