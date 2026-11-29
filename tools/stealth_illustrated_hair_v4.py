"""Original layered-fringe Hair V13 study for the illustrated Stealth Striker.

Keep the fitted scalp and accepted compact V12 crown. Narrow overlapping fringe
clumps have unequal shoulders, staggered ends and modest edge cuts, replacing
the broad foreground ribbons. Every lock retains full roots and root-to-tip UV.y.
"""
import math

from tools.unreal_build_stealth_face_hair import scalp, add, sub, mul, unit, cross
from tools.stealth_illustrated_hair_v2 import SplitLocks, _material


class LayeredLocks(SplitLocks):
    def torn_clump(self, controls, width, material=2, depth=.40, phase=0):
        """A full-root clump with offset edge cuts rather than a smooth ribbon.

        The width remains positive even at a cut and at the tip. All 25 rings
        and 12 sides remain connected; these are solid unequal shoulders, not
        disconnected mid-lock strips or opacity cutouts.
        """
        path = []
        for i in range(25):
            t = i/24
            weights = ((1-t)**3, 3*(1-t)**2*t, 3*(1-t)*t*t, t**3)
            path.append(tuple(sum(p[k]*w for p, w in zip(controls, weights)) for k in range(3)))
        points, triangles, uvs = [], [], []
        sections = 12
        for row, center in enumerate(path):
            t = row/24
            tangent = unit(sub(path[min(row+1, 24)], path[max(0, row-1)]))
            outward = unit((center[0]/64, (center[1]-1.8)/90, (center[2]-162.4)/144))
            across = unit(cross(tangent, outward))
            outward = unit(cross(across, tangent))
            # Small unequal roll and shoulders give separate planar accents,
            # without lifting free arches above the accepted crown.
            roll = (.12+.08*math.sin(phase))*math.sin(math.pi*t)
            wide = add(mul(across, math.cos(roll)), mul(outward, math.sin(roll)))
            deep = add(mul(outward, math.cos(roll)), mul(across, -math.sin(roll)))
            profile = max(.005, (1-t)**.68)*(.86+.38*math.sin(math.pi*t))
            center = add(center, mul(wide, .10*math.sin(t*6.3+phase)*math.sin(math.pi*t)**2))
            left_cut = .20*math.exp(-((t-(.57+.035*math.sin(phase)))/.075)**2)
            right_cut = .17*math.exp(-((t-(.76+.025*math.cos(phase)))/.07)**2)
            for j in range(sections):
                angle = j*2*math.pi/sections
                side = math.cos(angle)
                shoulder = 1-left_cut if side < 0 else 1-right_cut
                radius = width*.5*profile
                ridge = math.copysign(abs(math.sin(angle))**.68, math.sin(angle))
                channel = 1-.14*math.sin(angle*3+phase)**2*math.sin(math.pi*t)
                points.append(add(center, add(mul(wide, radius*side*shoulder),
                                              mul(deep, radius*depth*ridge*channel))))
                uvs.append((j/sections, t))
            if row:
                for j in range(sections):
                    a = (row-1)*sections+j
                    b = (row-1)*sections+(j+1)%sections
                    c = row*sections+j
                    d = row*sections+(j+1)%sections
                    triangles.extend(((a, c, b), (b, c, d)))
        self.append(points, triangles, uvs, material)
        self.locks += 1


def hair_geometry():
    geo = LayeredLocks()
    points, triangles, uv = [], [], []
    rows, columns = 18, 64
    for row in range(rows):
        for j in range(columns):
            phi = j*2*math.pi/columns
            front = max(0, math.cos(phi))
            end = 2.06-1.12*front**2
            theta = .015+row/(rows-1)*(end-.015)
            points.append(scalp(theta, phi))
            uv.append((j/columns, .2*row/(rows-1)))
            if row:
                a = (row-1)*columns+j
                b = (row-1)*columns+(j+1)%columns
                c = row*columns+j
                d = row*columns+(j+1)%columns
                triangles.extend(((a, b, c), (b, d, c)))
    geo.append(points, triangles, uv, 0)

    # A denser short upper tier breaks the long crown-to-side sweep. Keep the
    # two violet coverage tiers exactly as V11 so the neck and cheek coverage
    # do not recede as the top becomes more tousled.
    for layer in range(3):
        count = 14 if layer == 0 else 11
        for j in range(count):
            phi = math.radians(72+j*216/(count-1))+.105*math.sin(j*2.1+layer*.9)
            first = .32+layer*.30
            end = 1.52+layer*.25+.16*math.sin(j*1.7+layer*1.8)
            if layer == 0:
                first = .38+.06*math.sin(j*1.9)
                end = 1.24+.14*math.sin(j*1.7)
            path = []
            for i in range(25):
                t = i/24
                angle = phi+(.17+.10*math.sin(j*2.3))*math.sin(math.pi*t)
                lift = .28+.66*math.sin(math.pi*t)+(1.05+.58*math.cos(j*1.9)**2)*t**5
                p = scalp(first+(end-first)*t, angle, lift)
                path.append((p[0], p[1], p[2]+(.45+1.35*math.sin(j*1.8+layer))*t**5))
            width = (2.65+.35*math.cos(j*2.3) if layer == 0 else
                     3.65+.48*math.cos(j*2.3)-layer*.10)
            geo.lock(path, width, 2 if layer == 0 else 1,
                     .36 if layer == 0 else .33)

    # Nine independently shaped locks replace three broad fringe bundles.
    # Roots overlap, but the shoulders and ends diverge instead of running as
    # parallel ribbons. The lowest point stays above V12's eye-crossing limit.
    for index, (controls, width) in enumerate([
        ([(4.5, 3.3, 173.2), (1.8, 9.7, 175.4), (-4.7, 12.7, 169.2), (-7.0, 12.1, 164.1)], 2.25),
        ([(3.9, 3.7, 173.3), (1.1, 10.3, 175.0), (-6.3, 13.15, 169.8), (-8.9, 11.8, 164.8)], 2.10),
        ([(3.2, 3.5, 173.5), (.3, 9.4, 174.5), (-7.0, 12.4, 170.0), (-10.0, 10.4, 166.1)], 1.85),
        ([(2.8, 3.5, 174.0), (-1.5, 10.0, 174.6), (-7.7, 12.1, 169.1), (-11.8, 9.3, 165.8)], 2.35),
        ([(1.8, 3.6, 173.9), (-3.0, 9.9, 173.9), (-8.9, 11.5, 169.7), (-12.3, 9.0, 167.2)], 2.15),
        ([(.8, 2.9, 173.9), (-3.8, 8.6, 174.0), (-9.8, 10.5, 171.2), (-12.6, 8.7, 169.2)], 1.75),
        ([(5.5, 4.0, 172.0), (3.2, 10.0, 174.0), (.7, 13.0, 168.6), (-3.8, 12.3, 163.5)], 1.95),
        ([(5.7, 3.7, 172.3), (3.9, 9.8, 174.1), (1.7, 12.7, 169.1), (-2.1, 12.6, 164.8)], 1.55),
        ([(5.9, 3.1, 172.7), (4.6, 8.6, 174.0), (2.8, 11.7, 170.7), (-.4, 12.0, 167.3)], 1.60),
    ]):
        geo.torn_clump(controls, width, phase=index*.83)

    # Short top overlays break the long frontal highlights. Keep their control
    # points within the accepted crown envelope, with no raised return curls.
    for index, (controls, width) in enumerate([
        ([(3.4, 1.2, 174.0), (1.8, 5.1, 176.7), (-2.4, 8.0, 176.1), (-5.4, 8.8, 172.9)], 2.45),
        ([(1.0, 2.0, 174.1), (-1.9, 5.8, 176.1), (-6.0, 8.9, 173.8), (-8.7, 9.0, 170.3)], 2.35),
        ([(-1.3, 1.0, 174.1), (-4.3, 4.7, 175.6), (-8.1, 7.3, 173.0), (-10.5, 7.8, 170.8)], 2.30),
        ([(-3.6, -.8, 173.7), (-6.8, 2.8, 175.1), (-9.5, 5.3, 172.4), (-11.5, 5.4, 171.3)], 2.20),
        ([(4.3, 2.1, 173.6), (4.3, 5.9, 175.2), (2.0, 9.1, 173.6), (.6, 10.3, 171.1)], 2.10),
        ([(-5.5, 2.8, 171.4), (-8.1, 5.7, 172.9), (-10.9, 7.8, 170.3), (-12.0, 7.6, 168.5)], 1.95),
        ([(2.3, 2.4, 174.0), (.1, 6.4, 175.6), (-4.0, 9.4, 172.9), (-6.8, 10.5, 169.4)], 1.75),
        ([(-2.7, 1.8, 173.4), (-5.6, 5.7, 174.3), (-8.3, 8.0, 171.6), (-10.8, 8.4, 169.3)], 1.70),
    ]):
        geo.torn_clump(controls, width, depth=.38, phase=1.4+index*.97)

    # Compact crown tufts overlap the underlying mass. Their shallow shoulders
    # and outward cuts avoid the detached curling arches seen in the first
    # native portrait. Keep every full root and the existing split-lock count.
    for controls, width, split in [
        ([(3.0, .6, 173.9), (1.9, 2.2, 175.5), (-.8, 3.9, 175.8), (-4.4, 5.6, 174.1)], 3.0, -1),
        ([(1.4, -.8, 174.1), (-1.0, .4, 175.4), (-3.6, 1.6, 175.3), (-6.6, 2.8, 173.9)], 3.1, 0),
        ([(-1.6, -1.9, 173.9), (-4.0, -.5, 175.0), (-6.3, .7, 174.5), (-9.0, 2.0, 172.9)], 2.85, 1),
        ([(2.9, -2.1, 173.5), (4.4, -2.5, 175.4), (6.6, -3.3, 175.2), (8.9, -3.7, 173.8)], 2.95, 1),
        ([(4.8, -.3, 173.2), (7.0, .5, 174.6), (9.3, 1.5, 174.0), (11.5, 2.1, 172.6)], 2.9, -1),
        ([(.1, -3.0, 173.8), (-1.1, -3.6, 174.8), (-2.7, -4.2, 174.9), (-4.8, -4.9, 173.8)], 2.5, 0),
        ([(-4.0, -3.0, 173.2), (-5.8, -3.5, 174.5), (-7.7, -2.9, 174.0), (-9.7, -1.7, 172.3)], 2.8, 0),
        ([(5.6, 2.0, 172.5), (7.3, 3.5, 173.8), (9.3, 4.2, 172.9), (11.9, 3.5, 171.4)], 2.95, 1),
        ([(-1.1, -5.2, 173.3), (-2.7, -6.0, 174.4), (-4.5, -6.6, 174.0), (-6.9, -6.7, 172.4)], 2.6, 0),
    ]:
        geo.clump(controls, width, 2, .38, split)

    # Keep the main temple/cheek coverage, then refine the two forward violet
    # bundles separately so they share the layered, unequal foreground tips.
    for controls, width, material, split in [
        ([(5.4, 2.4, 172), (8.8, 6.5, 172.3), (9.1, 7.5, 167.6), (13, 4.4, 168.8)], 3.5, 2, 1),
        ([(6.4, 0, 169), (10, 3.6, 171), (10.4, 4.9, 165), (13.2, 1.5, 165.7)], 3.4, 2, -1),
        ([(6.7, -1.8, 167), (10, -.5, 167), (11, 2.8, 161.5), (13, .2, 162.8)], 3.4, 1, 1),
        ([(-6.4, 2.7, 169), (-10.4, 7.3, 169.8), (-10.9, 9.4, 162.7), (-13.5, 7.3, 163.2)], 3.4, 2, -1),
        ([(-7.6, 1.2, 166.6), (-10.8, 5.5, 165.8), (-9.5, 8.2, 157.6), (-12, 6.2, 157.1)], 3.6, 1, 1),
        ([(-7.5, -.3, 164.2), (-11.4, 2.4, 162.5), (-10, 5.2, 155.4), (-12.6, 2.8, 155.9)], 3.3, 1, -1),
        ([(-6.8, -2.4, 162.7), (-9.8, .2, 160), (-8.5, 3, 153.9), (-10.8, .6, 154.3)], 3.0, 1, 0),
        ([(7.6, .2, 165.3), (11, 2.5, 164.1), (9.7, 4.4, 158.4), (12.2, 1.8, 159.8)], 3.5, 1, 1),
        ([(7.1, -2, 163.7), (10.3, .3, 161.8), (9.1, 2.7, 156.6), (11.8, .3, 157.6)], 3.2, 1, -1),
    ]:
        geo.clump(controls, width, material, .32, split)

    for index, (controls, width) in enumerate([
        ([(-7.5, 3.3, 165.8), (-10.3, 7.3, 165.0), (-9.7, 8.5, 158.8), (-11.6, 6.8, 157.7)], 1.85),
        ([(-7.8, 3.0, 166.0), (-10.6, 7.0, 165.2), (-10.2, 8.3, 160.5), (-12.1, 6.7, 159.0)], 1.15),
        ([(7.6, 2.5, 165.9), (10.3, 5.6, 165.0), (9.5, 7.0, 160.1), (12.1, 4.8, 160.3)], 1.95),
        ([(7.8, 2.2, 166.3), (10.7, 5.3, 165.4), (10.5, 6.5, 162.1), (12.6, 4.7, 161.4)], 1.20),
    ]):
        geo.torn_clump(controls, width, material=1, depth=.38, phase=index*1.21)

    for controls, width in [
        ([(-7.4, 5.5, 170), (-10.8, 8.2, 170.2), (-12.5, 8.5, 166.2), (-14.5, 6.9, 166.9)], 1.15),
        ([(-8, 2.2, 163.1), (-10.5, 5.4, 161.7), (-11.6, 6.1, 158), (-14.1, 4.9, 159)], 1.3),
        ([(8.8, 1.2, 168.3), (11.8, 3.2, 168.7), (12.5, 3.1, 166.1), (14.6, 1.4, 166.8)], 1.1),
        ([(8.5, -.9, 163), (11.1, .5, 161.9), (11.8, 1.2, 159.7), (13.7, -.3, 160.8)], 1.2),
    ]:
        geo.clump(controls, width, 1, .28)
    return geo


def hair_materials():
    # Keep dark roots, matte broken highlights and the established violet dye.
    # New names prevent changes to the accepted prior materials.
    return [_material('StealthIllustratedScalp_V13', (.012, .009, .022), .95, .08),
            _material('StealthIllustratedViolet_V13', (.38, .047, .66), .20, .84),
            _material('StealthIllustratedFringe_V13', (.095, .018, .18), .74, .78)]
