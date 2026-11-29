"""Original vector ink for Aura, shared by an SVG study and the skin shader.

Coordinates are in an unwrapped shoulder/upper-arm panel. Curved, tapered
ribbons and an angular horned crest echo the approved artwork's ink language.
They are authored here; no third-party tattoo image or raster texture is used.
"""
# Cubic controls, starting/ending half-width. Dark strokes are deliberately
# separated by open skin so the pattern reads at the desktop avatar's size.
STROKES = [
    ((.04,.66),(.83,.51),(.46,.19),(-.20,.22),.115,.10),
    ((-.20,.22),(-.82,.25),(-.60,-.24),(-.08,-.28),.10,.085),
    ((-.08,-.28),(.55,-.33),(.66,-.57),(.25,-.71),.085,.050),
    ((.25,-.71),(-.15,-.90),(-.35,-.63),(-.13,-.95),.050,.003),
    ((-.08,.65),(-.48,.83),(-.75,.89),(-.81,.62),.085,.004),
    ((-.16,.48),(-.84,.63),(-.95,.34),(-.57,.27),.09,.004),
    ((-.46,.08),(-.84,.19),(-.94,-.04),(-.76,-.22),.08,.003),
    ((-.30,-.25),(-.81,-.25),(-.87,-.57),(-.52,-.70),.07,.004),
    ((.31,.45),(.90,.55),(.95,.23),(.78,.05),.075,.003),
    ((.27,.09),(.81,.08),(.88,-.19),(.66,-.34),.065,.003),
    ((.27,-.40),(.79,-.38),(.88,-.66),(.64,-.82),.06,.003),
    ((-.49,.74),(-.41,.94),(-.20,.98),(-.17,.80),.04,.004),
    ((.25,.89),(.36,1.05),(.65,.98),(.77,.88),.06,.003),
    ((-.04,.42),(.24,.45),(.36,.30),(.12,.29),.025,.006),
    ((-.29,.02),(-.44,-.06),(-.30,-.17),(-.14,-.12),.025,.005),
    ((.05,-.43),(.28,-.43),(.37,-.56),(.23,-.62),.023,.004),
]
HEAD = [(-.16,.66),(-.02,.85),(.17,.91),(.32,.83),(.37,.72),
        (.58,.65),(.46,.54),(.20,.58),(.05,.52),(-.01,.64)]
HORN = [(-.01,.83),(-.12,1.00),(.10,.89)]
EYE = [(.13,.77),(.29,.78),(.26,.72),(.17,.71)]
MOUTH = [(.24,.64),(.50,.64),(.40,.59),(.27,.61)]
CUTS = [
    ((.06,.65),(.69,.48),(.40,.22),(-.18,.23),.020,.008),
    ((-.22,.22),(-.68,.23),(-.56,-.20),(-.12,-.27),.018,.005),
]
FINE_STROKES = [
    ((-.27,.69),(-.51,.76),(-.66,.72),(-.68,.62),.019,.004),
    ((-.31,.52),(-.63,.55),(-.78,.43),(-.64,.36),.020,.004),
    ((-.55,.05),(-.73,.03),(-.79,-.07),(-.73,-.13),.017,.003),
    ((-.44,-.33),(-.63,-.36),(-.70,-.49),(-.58,-.57),.018,.003),
    ((.46,.46),(.67,.42),(.73,.30),(.70,.20),.020,.004),
    ((.43,.03),(.65,-.02),(.69,-.13),(.65,-.20),.018,.004),
    ((.51,-.48),(.68,-.52),(.72,-.65),(.66,-.71),.017,.004),
    ((-.01,.96),(.04,1.02),(.16,1.02),(.20,.96),.018,.004),
]
CONTOUR_STROKES = [
    ((-.14,.77),(-.37,.86),(-.62,.96),(-.86,.83),.032,.003),
    ((-.21,.62),(-.47,.68),(-.70,.67),(-.88,.49),.030,.003),
    ((-.35,.38),(-.61,.40),(-.85,.27),(-.91,.09),.027,.003),
    ((-.43,.15),(-.67,.22),(-.78,.09),(-.89,-.10),.027,.003),
    ((-.39,-.13),(-.67,-.09),(-.86,-.31),(-.79,-.50),.026,.003),
    ((-.17,-.38),(-.51,-.35),(-.71,-.62),(-.64,-.82),.025,.003),
    ((.40,.56),(.70,.67),(.88,.57),(.99,.39),.030,.003),
    ((.42,.28),(.68,.30),(.88,.17),(.96,-.02),.027,.003),
    ((.18,-.12),(.54,-.09),(.76,-.28),(.87,-.45),.027,.003),
    ((.41,-.59),(.61,-.66),(.66,-.85),(.51,-.96),.025,.003),
]
CONTOUR_CUTS = [
    ((.08,.62),(.46,.52),(.52,.39),(.33,.31),.024,.006),
    ((-.17,.19),(-.51,.16),(-.55,-.01),(-.35,-.14),.022,.006),
    ((.01,-.31),(.33,-.37),(.45,-.48),(.32,-.60),.019,.004),
]
WAIST_CURLS = [
    ((0,.65),(.55,.56),(.47,.03),(.08,-.24),.027,.009),
    ((0,-.65),(-.52,-.51),(-.45,.02),(-.08,.25),.027,.009),
    ((.10,.37),(.29,.38),(.34,.21),(.20,.14),.020,.005),
    ((-.10,-.37),(-.29,-.38),(-.34,-.21),(-.20,-.14),.020,.005),
]

# Finer secondary curls follow the main shoulder ribbons, with open channels
# through the broadest turns so the ink reads as linework on curved skin.
FLOW_STROKES = [
    ((-.40,.85),(-.55,1.02),(-.82,.98),(-.91,.72),.018,.002),
    ((.50,.79),(.78,.86),(.98,.68),(.93,.52),.021,.003),
    ((-.65,.29),(-.95,.38),(-1.01,.12),(-.94,-.02),.018,.002),
    ((.66,-.17),(.96,-.25),(.98,-.47),(.84,-.61),.018,.002),
    ((-.47,-.65),(-.70,-.75),(-.57,-.96),(-.37,-.99),.017,.002),
]
FLOW_CUTS = [
    ((-.32,.56),(-.58,.62),(-.73,.50),(-.69,.39),.016,.004),
    ((.47,.45),(.71,.49),(.84,.34),(.81,.22),.016,.004),
    ((.39,-.44),(.69,-.45),(.78,-.60),(.70,-.72),.014,.003),
]

# Short, swept ribs describe the inside of each turn without filling the open
# skin channels. These follow the crest's flow rather than adding another border.
FEATHER_STROKES = [
    ((.22,.49),(.29,.53),(.35,.54),(.40,.53),.017,.002),
    ((.25,.43),(.34,.47),(.41,.47),(.46,.44),.016,.002),
    ((.24,.36),(.35,.39),(.44,.37),(.48,.33),.015,.002),
    ((-.25,.12),(-.34,.11),(-.40,.06),(-.41,.01),.016,.002),
    ((-.19,.04),(-.29,.03),(-.35,-.03),(-.34,-.08),.015,.002),
    ((.17,-.34),(.25,-.32),(.34,-.36),(.37,-.40),.016,.002),
    ((.21,-.42),(.31,-.40),(.39,-.44),(.41,-.49),.014,.002),
]

# V7 folds the longest outer prongs back into unequal curls. Each pair shares
# a tangent and width at its join, so the silhouette flows into a fine hook
# instead of ending in another straight, evenly spaced branch.
CURLED_STROKES = [
    ((-.08,.65),(-.42,.88),(-.80,.92),(-.84,.68),.070,.035),
    ((-.84,.68),(-.87,.50),(-.65,.48),(-.63,.65),.035,.003),
    ((-.16,.48),(-.55,.66),(-.89,.54),(-.84,.31),.073,.036),
    ((-.84,.31),(-.81,.17),(-.61,.22),(-.61,.34),.036,.003),
    ((-.46,.08),(-.73,.22),(-.93,.02),(-.80,-.19),.065,.029),
    ((-.80,-.19),(-.70,-.35),(-.54,-.22),(-.61,-.13),.029,.003),
    ((-.30,-.25),(-.66,-.23),(-.88,-.59),(-.63,-.73),.057,.025),
    ((-.63,-.73),(-.45,-.83),(-.31,-.68),(-.46,-.61),.025,.003),
    ((.31,.45),(.72,.62),(.97,.32),(.80,.12),.064,.032),
    ((.80,.12),(.70,.00),(.52,.12),(.62,.22),.032,.003),
    ((.27,.09),(.70,.12),(.90,-.24),(.69,-.38),.057,.028),
    ((.69,-.38),(.54,-.48),(.39,-.33),(.53,-.26),.028,.003),
    ((.27,-.40),(.72,-.36),(.88,-.72),(.63,-.85),.050,.022),
    ((.63,-.85),(.47,-.93),(.34,-.79),(.46,-.73),.022,.003),
    ((-.49,.74),(-.41,.94),(-.20,.98),(-.17,.80),.035,.003),
    ((.25,.89),(.43,1.04),(.70,.98),(.77,.80),.046,.003),
]
CURL_CONTOURS = [
    ((-.17,.78),(-.48,1.04),(-.93,.94),(-.96,.66),.025,.002),
    ((-.32,.40),(-.65,.62),(-1.00,.39),(-.94,.18),.023,.002),
    ((-.44,-.10),(-.87,-.07),(-1.00,-.45),(-.83,-.58),.022,.002),
    ((-.16,-.48),(-.52,-.48),(-.69,-.91),(-.36,-.99),.021,.002),
    ((.40,.65),(.80,.82),(1.02,.51),(.97,.30),.025,.002),
    ((.38,.28),(.89,.28),(1.01,-.10),(.93,-.25),.023,.002),
    ((.40,-.55),(.91,-.47),(.95,-.93),(.63,-.99),.020,.002),
]
CURL_CUTS = [
    ((-.20,.50),(-.51,.64),(-.77,.52),(-.78,.37),.019,.004),
    ((.35,.45),(.68,.55),(.86,.33),(.77,.19),.018,.004),
    ((-.37,-.28),(-.64,-.32),(-.78,-.59),(-.61,-.66),.016,.003),
    ((.33,-.41),(.66,-.41),(.80,-.69),(.63,-.79),.015,.003),
]
WAIST_FRAME_V7 = [
    ((0,.86),(.15,.62),(.55,.36),(.45,.04),.016,.033),
    ((.45,.04),(.38,-.20),(.10,-.50),(0,-.86),.033,.003),
    ((0,-.86),(-.15,-.62),(-.55,-.36),(-.45,-.04),.016,.033),
    ((-.45,-.04),(-.38,.20),(-.10,.50),(0,.86),.033,.003),
    ((0,.62),(-.04,.22),(.06,-.17),(0,-.65),.022,.006),
]


def drawing_strokes(version):
    if version not in (1,2,3,4,5,6,7):
        raise ValueError('Unknown tattoo study')
    if version == 7:
        core = [(a,b,c,d,r0*.78,r1*.78) for a,b,c,d,r0,r1 in STROKES[:4]]
        return core+CURLED_STROKES+CURL_CONTOURS+STROKES[13:]+FEATHER_STROKES
    strokes = STROKES
    if version >= 3:
        # More skin between the main ribbons gives the interior linework room.
        width = .78 if version>=5 else .86
        strokes = [(a,b,c,d,r0*width,r1*width) for a,b,c,d,r0,r1 in STROKES]
    return (strokes+(FINE_STROKES if version>=2 else [])+
            (CONTOUR_STROKES if version>=3 else [])+(FLOW_STROKES if version>=5 else [])+
            (FEATHER_STROKES if version>=6 else []))


def drawing_cuts(version):
    if version == 7:
        return CUTS+CONTOUR_CUTS+CURL_CUTS
    return CUTS+(CONTOUR_CUTS if version>=3 else [])+(FLOW_CUTS if version>=5 else [])


def segments(strokes=STROKES):
    for p0,p1,p2,p3,r0,r1 in strokes:
        previous=p0
        for i in range(1,13):
            t=i/12; a=1-t
            point=tuple(a*a*a*p0[k]+3*a*a*t*p1[k]+3*a*t*t*p2[k]+t*t*t*p3[k] for k in range(2))
            yield previous,point,r0+(r1-r0)*(i-.5)/12
            previous=point


def shader(version=1):
    """Small distance-field panel evaluated in the skinned mesh's rest frame."""
    lines=['''
struct InkShape {
    float segment(float2 p,float2 a,float2 b,float r) {
        float2 v=b-a;
        return length(p-a-v*saturate(dot(p-a,v)/max(dot(v,v),1e-8)))-r;
    }
    float panel(float2 q) {
        float d=10;
''']
    for a,b,r in segments(drawing_strokes(version)):
        lines.append(f'd=min(d,segment(q,float2({a[0]:.6f},{a[1]:.6f}),float2({b[0]:.6f},{b[1]:.6f}),{r:.6f}));')
    # Winding-independent polygon interiors. Straight edges keep the crest
    # crisp while the surrounding ink follows smoothly tapered curves.
    for name,polygon in [('head',HEAD),('horn',HORN),('eye',EYE),('mouth',MOUTH)]:
        lines.append(f'bool {name}=false;')
        for a,b in zip(polygon,polygon[1:]+polygon[:1]):
            if abs(b[1]-a[1])>1e-8:
                lines.append(f'if ((q.y>{a[1]:.6f}) != (q.y>{b[1]:.6f})) {name} = {name} != (q.x < ({b[0]-a[0]:.6f})*(q.y-({a[1]:.6f}))/({b[1]-a[1]:.6f})+({a[0]:.6f}));')
    lines.append('float cut=10;')
    for a,b,r in segments(drawing_cuts(version)):
        lines.append(f'cut=min(cut,segment(q,float2({a[0]:.6f},{a[1]:.6f}),float2({b[0]:.6f},{b[1]:.6f}),{r:.6f}));')
    lines.append('''
        float aa=max(fwidth(q.x)+fwidth(q.y),.003);
        float ink=max(1-smoothstep(-aa,aa,d),(head||horn)?1:0);
        return (eye||mouth)?0:ink*smoothstep(-aa,aa,cut);
    }
};
InkShape shape;
float ink=0;
// Positive X is Aura's left arm, on the viewer's right in the default view.
// Angular mapping wraps the drawing around the deltoid rather than projecting
// a flat decal through the arm. Rest-space coordinates follow every pose.
[branch] if (P.x>12 && P.x<37 && P.z>113 && P.z<146) {
    float3 axis=normalize(float3(13.5,.6,-22.2));
    float3 front=normalize(float3(0,1,0)-axis*axis.y);
    float3 side=normalize(cross(axis,front));
    float3 v=P-float3(17,-1.9,142);
    float along=dot(v,axis);
    float3 radial=v-axis*along;
    float angle=atan2(dot(radial,front),dot(radial,side));
    float2 q=float2((angle-1.40)/1.25,1-along/12.8);
    if(abs(q.x)<1.04 && abs(q.y)<1.06) ink=shape.panel(q);
}
// A small matching crest above the belt, contained in exposed waist skin.
[branch] if(P.x>7 && P.x<14 && P.z>100.3 && P.z<108.5 && P.y>5) {
    float2 q=float2((P.x-10.7)/2.8,(P.z-104.4)/4.1);
    float d=abs(q.x)*.85+abs(q.y)*.5-.42;
    float ring=abs(d)-.045;
    float aa=max(fwidth(q.x)+fwidth(q.y),.006);
    float crest=1-smoothstep(-aa,aa,ring);
    float spire=shape.segment(q,float2(0,-.86),float2(0,.86),.035);
    ink=max(ink,max(crest,1-smoothstep(-aa,aa,spire)));
}
return lerp(BaseColor,float3(.014,.011,.022),saturate(ink)*.92);
''')
    code='\n'.join(lines)
    if version>=2:
        # Keep a subpixel soft edge instead of blurring multiple pixels of the
        # small desktop tattoo. The added fine strokes stay separated from ink.
        code=code.replace('max(fwidth(q.x)+fwidth(q.y),.003)',
                          'max(.45*(fwidth(q.x)+fwidth(q.y)),.002)')
    if version>=3:
        # The cylindrical projection also intersects the chest behind the arm.
        # Limit its radius so added contours cannot stretch onto that surface.
        code=code.replace('ink=shape.panel(q);',
                          'ink=shape.panel(q)*(1-smoothstep(7.3,8.2,length(radial)));')
    if version>=4:
        code=code.replace('(P.x-10.7)/2.8,(P.z-104.4)/4.1','(P.x-10.7)/2.2,(P.z-104.4)/2.9')
        detail=['float curls=10;']
        for a,b,r in segments(WAIST_CURLS):
            detail.append(f'curls=min(curls,shape.segment(q,float2({a[0]:.6f},{a[1]:.6f}),float2({b[0]:.6f},{b[1]:.6f}),{r:.6f}));')
        detail.append('ink=max(ink,1-smoothstep(-aa,aa,curls));')
        anchor='ink=max(ink,max(crest,1-smoothstep(-aa,aa,spire)));'
        code=code.replace(anchor,anchor+'\n'+'\n'.join(detail))
    if version == 7:
        # Use the same rest-space bounds, replacing only the straight diamond
        # and center bar with a fine tapered frame shared with the SVG study.
        frame=['float frame=10;']
        for a,b,r in segments(WAIST_FRAME_V7):
            frame.append(f'frame=min(frame,shape.segment(q,float2({a[0]:.6f},{a[1]:.6f}),float2({b[0]:.6f},{b[1]:.6f}),{r:.6f}));')
        frame.append('ink=max(ink,1-smoothstep(-aa,aa,frame));')
        code=code.replace('ink=max(ink,max(crest,1-smoothstep(-aa,aa,spire)));','\n'.join(frame))
        code=code.replace('saturate(ink)*.92','saturate(ink)*.96')
    return code


def svg(version=1):
    width=4.6 if version>=4 else 2.2
    pieces=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1.1 -1.1 {width} 2.2">',
            '<title>Aura original curling shoulder ink</title>', '<g transform="scale(1,-1)" fill="#25202e">']
    for a,b,r in segments(drawing_strokes(version)):
        pieces.append(f'<path d="M {a[0]} {a[1]} L {b[0]} {b[1]}" stroke="#25202e" stroke-width="{2*r}" stroke-linecap="round"/>')
    for polygon in (HEAD,HORN):
        pieces.append('<polygon points="'+' '.join(f'{x},{y}' for x,y in polygon)+'"/>')
    # White here denotes negative space in the vector study; on the character
    # the shader leaves the underlying skin visible.
    for polygon in (EYE,MOUTH):
        pieces.append('<polygon fill="white" points="'+' '.join(f'{x},{y}' for x,y in polygon)+'"/>')
    for a,b,r in segments(drawing_cuts(version)):
        pieces.append(f'<path d="M {a[0]} {a[1]} L {b[0]} {b[1]}" stroke="white" stroke-width="{2*r}" stroke-linecap="round"/>')
    if version>=4:
        pieces.append('</g><g transform="translate(2.4,0) scale(1,-1)" fill="none" stroke="#25202e" stroke-linecap="round">')
        if version == 7:
            for a,b,r in segments(WAIST_FRAME_V7):
                pieces.append(f'<path d="M {a[0]} {a[1]} L {b[0]} {b[1]}" stroke-width="{2*r}"/>')
        else:
            pieces.append('<path d="M 0 .84 L .494 0 L 0 -.84 L -.494 0 Z M 0 -.86 L 0 .86" stroke-width=".07"/>')
        for a,b,r in segments(WAIST_CURLS):
            pieces.append(f'<path d="M {a[0]} {a[1]} L {b[0]} {b[1]}" stroke-width="{2*r}"/>')
    return '\n'.join(pieces+['</g></svg>'])
