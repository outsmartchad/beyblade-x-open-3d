"""The single-lobe family has a short flat at its apex and two long planar cheeks."""
from math import sin,cos,radians,pi,degrees
# Angular stations in degrees, and radius from socket axis in mm.
# Each pair of stations spans a chord, keeping the shoulder creases out of the smoothing pass.
PROFILE=[(-180,15.02),(-171,15.21),(-164,15.51),(-152,15.54),(-141,15.58),(-131,15.55),
         (-119,15.60),(-108,15.68),(-103,15.94),(-98,15.94),(-94,15.61),(-83,15.55),
         (-72,15.52),(-63,15.53),(-55,15.61),(-48,15.84),(-44,15.86),(-34,16.58),
         (-20,17.80),(-9,19.81),(-2,20.98),(2,20.98),(9,19.81),(19,17.94),
         (33,16.65),(45,15.97),(49,15.78),(54,15.52),(65,15.52),(76,15.54),(88,15.57),
         (96,15.56),(100,15.87),(107,15.87),(113,15.68),(125,15.61),(136,15.58),
         (149,15.55),(161,15.57),(169,15.28),(180,15.02)]
def contact_radius(a):
    angle=(degrees(a)+180)%360-180
    for (a0,r0),(a1,r1) in zip(PROFILE,PROFILE[1:]):
        if angle<=a1:
            return r0*r1*sin(radians(a1-a0))/(r1*sin(radians(a1-angle))+r0*sin(radians(angle-a0)))
    return PROFILE[-1][1]
def single_section(a,phase,h):
    from parts import ridge
    t=((a-phase+pi)%(2*pi))-pi
    r=contact_radius(t)
    f=ridge(t,0,radians(49),.12)
    top=h-.37+.46*f
    bot=-h+.19+.19*(1-f)
    inset=ridge(abs(t)-radians(31),radians(3),radians(7),.08)
    ledge=1.01+.42*f
    # hard bevel on top and bottom of tooth, with a flat flank across the parting line
    return [(12.24,bot+.33),(12.72,bot),(r-1.06,bot),(r-.81,bot+.08),(r-.14,bot+.71),
        (r-.055,bot+.83),(r-.055,-.24),(r-.255,-.13),(r-.255,-.025),(r-.012,.072),
        (r,top-.96),(r-.037,top-.81),(r-.73,top-.18),(r-.93,top-.04),
        (r-ledge,top-.04),(r-ledge-.14,top-.21),(13.78,top-.38-.24*inset),
        (13.32,h-.79),(12.64,h-.79),(12.22,h-.94),(12.15,-h+.69)]
def insert(body,a,h,shell,rim,low):
    def top(x,y):
        # Coordinates relative to the point of the tooth.
        d=x*cos(a)+y*sin(a)
        return h-.17+.039*(d-14.4)
    body.polygon('Triangular_setback',[(13.3,-3.53),(14.5,-3.46),(17.86,-.59),(18.08,0),
        (17.86,.59),(14.56,3.37),(13.3,3.42)],a,h-.84,top,low,.066)
    for s in (-1,1):
        body.polygon('Crown_chamfer',[(13.6,3.66*s),(14.73,3.4*s),(17.8,.55*s),
            (17.32,.32*s),(14.32,2.69*s),(13.52,2.89*s)],a,h-.58,lambda x,y:top(x,y)+.143,rim,.038)
    body.radial('Index_rib',a,13.3,17.43,.38,.14,h-.78,h+.09,shell,.042)
    body.radial('Inner_step',a,13.36,14.28,2.48,2.06,h-.56,h+.055,shell,.077)
    body.polygon('Lower_tooth_return',[(13.1,-3.48),(15.10,-2.69),(18.64,-.52),(18.64,.52),
                    (15.25,2.56),(13.19,3.56)],a,-h+.016,-h+.54,low,.051)
    for side in (-1,1):
        body.polygon('Undercut_rib',[(13.0,side*2.89),(14.7,side*2.62),(18.44,side*.54),
            (17.68,side*.34),(14.23,side*2.12),(12.85,side*2.14)],a,-h-.08,-h+.66,rim,.036)
