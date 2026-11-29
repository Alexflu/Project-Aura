"""Original broken-sweep Hair V14 study for the illustrated Stealth Striker.

Reuse the accepted V13 scalp, compact crown and violet layers verbatim. Only
the 17 foreground locks change: a central long fringe, shorter independent
neighbors and alternating outward layers replace the nearly parallel sweep.
All locks retain full roots, 25 rings and root-to-tip UV.y for bounded motion.
"""
from tools.stealth_illustrated_hair_v2 import _material
from tools.stealth_illustrated_hair_v4 import LayeredLocks, hair_geometry as previous_geometry


VERTICES_PER_LOCK = 25*12
TRIANGLES_PER_LOCK = 24*12*2


def _append_locks(target, source, material, first, count):
    """Copy whole disconnected lock surfaces, rebasing their triangle indices.

    The named V13 source is immutable. Reject an unexpected topology rather
    than silently cutting a different surface if that source ever changes.
    """
    points, triangles, uvs = source.parts[material]
    begin = first*VERTICES_PER_LOCK
    end = (first+count)*VERTICES_PER_LOCK
    start_triangle = first*TRIANGLES_PER_LOCK
    end_triangle = (first+count)*TRIANGLES_PER_LOCK
    selected = triangles[start_triangle:end_triangle]
    if end > len(points) or len(selected) != count*TRIANGLES_PER_LOCK:
        raise RuntimeError('Unexpected prior hair lock range')
    if any(index < begin or index >= end for triangle in selected for index in triangle):
        raise RuntimeError('Prior hair has triangles crossing a preserved lock range')
    target.append(points[begin:end],
                  [tuple(index-begin for index in triangle) for triangle in selected],
                  uvs[begin:end], material)
    target.locks += count


def hair_geometry():
    previous = previous_geometry()
    if set(previous.parts) != {0, 1, 2} or previous.locks != 92:
        raise RuntimeError('Expected the accepted three-section Hair V13 foundation')
    if (len(previous.parts[0][0]) != 1152 or
            len(previous.parts[1][0]) != 41*VERTICES_PER_LOCK or
            len(previous.parts[2][0]) != 51*VERTICES_PER_LOCK):
        raise RuntimeError('The accepted Hair V13 foundation topology has changed')

    geo = LayeredLocks()
    geo.append(*previous.parts[0], 0)
    # Dark section: 14 rear locks, 17 foreground locks, then 14 compact crown
    # and 6 temple locks. Preserve the original section insertion order.
    _append_locks(geo, previous, 2, 0, 14)
    _append_locks(geo, previous, 1, 0, 41)

    # The longest inner lock now falls from nearer the center part. Its two
    # neighbors end substantially higher and at different depths, so they
    # cannot read as three strips merged into one broad forehead ribbon.
    # Alternate outer long locks with shorter outward cuts instead of giving
    # every point the same diagonal sweep and nearly equal length.
    fringe = [
        ([(2.1, 3.4, 173.8), (1.3, 9.3, 174.9), (-1.8, 13.0, 167.7), (-3.8, 12.3, 163.5)], 2.10, .42),
        ([(3.9, 3.2, 173.2), (3.6, 8.2, 174.5), (1.4, 12.3, 170.9), (-.2, 12.4, 168.1)], 1.80, .38),
        ([(2.6, 3.3, 173.6), (1.6, 8.8, 174.1), (-1.3, 12.6, 170.9), (-3.2, 12.0, 168.2)], 1.90, .40),
        ([(1.0, 3.4, 173.9), (-.2, 9.6, 174.5), (-5.5, 12.9, 169.2), (-7.3, 12.0, 164.2)], 2.40, .40),
        ([(-.3, 3.2, 173.9), (-1.8, 9.2, 174.2), (-6.8, 12.4, 169.9), (-9.3, 11.5, 165.7)], 2.15, .38),
        ([(-1.4, 2.5, 173.6), (-4.0, 8.2, 173.5), (-8.0, 10.9, 170.8), (-11.0, 10.1, 168.2)], 2.05, .42),
        ([(-3.4, 1.9, 173.4), (-5.4, 5.8, 174.1), (-8.4, 8.1, 172.6), (-11.8, 7.8, 171.2)], 1.90, .38),
        ([(-2.0, 3.1, 173.5), (-4.8, 9.3, 173.2), (-8.6, 11.4, 169.4), (-11.9, 9.4, 166.4)], 1.80, .40),
        ([(.2, 3.8, 173.8), (-1.0, 10.0, 173.8), (-4.3, 13.0, 168.3), (-6.6, 12.3, 164.9)], 1.55, .38),
    ]
    for index, (controls, width, depth) in enumerate(fringe):
        geo.torn_clump(controls, width, depth=depth, phase=index*.91)

    # Short overlays follow both sides of the part. Two turn toward the exposed
    # temple, creating an asymmetric branching rhythm instead of a comb of
    # parallel leftward lines. Their tips fall outward/downward, with no hooks
    # raised above the accepted compact crown.
    overlays = [
        ([(2.8, 1.8, 174.0), (1.5, 5.5, 175.4), (-1.4, 8.2, 174.3), (-3.4, 9.4, 172.0)], 2.15),
        ([(.5, 1.9, 174.1), (-1.1, 5.2, 175.0), (-4.1, 8.0, 173.2), (-6.2, 9.2, 170.4)], 2.20),
        ([(-1.6, .5, 173.9), (-3.9, 4.1, 174.8), (-6.3, 7.0, 173.0), (-9.2, 7.7, 171.5)], 2.35),
        ([(-3.4, -.8, 173.7), (-6.2, 2.4, 174.9), (-9.0, 5.4, 172.9), (-11.1, 6.0, 172.0)], 2.25),
        ([(3.5, 2.3, 173.5), (5.3, 5.0, 174.1), (6.6, 7.6, 171.8), (8.2, 7.0, 170.1)], 2.15),
        ([(2.8, 3.4, 173.2), (4.1, 7.0, 173.3), (4.5, 10.0, 171.3), (5.8, 9.3, 169.6)], 1.85),
        ([(-4.5, 3.0, 172.2), (-7.4, 6.6, 173.0), (-9.4, 9.0, 171.0), (-12.3, 8.3, 169.4)], 1.65),
        ([(.7, 3.0, 174.1), (-.2, 7.5, 174.1), (-2.2, 10.3, 171.9), (-4.7, 11.1, 169.8)], 1.70),
    ]
    for index, (controls, width) in enumerate(overlays):
        geo.torn_clump(controls, width, depth=.38, phase=1.7+index*1.03)

    _append_locks(geo, previous, 2, 31, 20)
    return geo


def hair_materials():
    # Preserve the approved dark roots, violet ends and matte broken streaks.
    # Distinct names leave every earlier study's materials untouched.
    return [_material('StealthIllustratedScalp_V14', (.012, .009, .022), .95, .08),
            _material('StealthIllustratedViolet_V14', (.38, .047, .66), .20, .84),
            _material('StealthIllustratedFringe_V14', (.095, .018, .18), .74, .78)]
