"""Catalog-specific molded part geometry. Measurements and elevations are in millimetres.
Each code refers to one shared encyclopedia mesh, with one representative catalog colorway.
"""
from studio import *
from single import contact_radius, single_section, insert

# Outer lip / core, representative color pairs.
RATCHETS={
    '0-60':'dde4e6 9aa8b2','0-70':'8c7dd6 b89a08','0-80':'707fde c8ef31',
    '1-50':'d8c6ec bf7110','1-60':'314459 c6cfdb','1-70':'dedddb ffb607','1-80':'25222e bcb6be',
    '2-60':'373fa5 e03d5a','2-70':'802229 8b1629','2-80':'1d1b20 71635a',
    '3-60':'eed32f 1db4d5','3-70':'dde3ee 1a45c2','3-80':'0d9475 dce5ed','3-85':'b71926 c0202c',
    '4-50':'008cca e2e6ef','4-55':'158df0 4fcbf6','4-60':'90274c f0eff1','4-70':'df3651 648699','4-80':'e99d12 f4deb4',
    '5-50':'f66316 21232a','5-60':'172433 445365','5-70':'b7329d 8e1bce','5-80':'268ad8 f3580c',
    '6-60':'282184 8629be','6-70':'08baca 89b8d0','6-80':'d8dcea f4f4f3',
    '7-55':'16c3aa 30d2bb','7-60':'963018 d6c9c8','7-70':'2a58e0 2e3b4a','7-80':'523346 ec3963',
    '8-70':'9abc09 109d90','8-80':'112463 bdc9dc',
    '9-60':'7c2745 e6e7e3','9-65':'f1ce48 ffdf72','9-70':'08677d 311954','9-80':'dda033 36d7ba',
    'M-65':'c4081c b70b1d','M-85':'c81519 c91a21'}
def offset_colour(col,factor,white=0):
    return [min(1.,i*factor+white) for i in rgb(col)]
def polar(a,r,y=0):return (r*cos(a)-y*sin(a),r*sin(a)+y*cos(a))

class Mould:
    def __init__(self):
        self.p=[]
    def turn(self,name,outline,m,n=96,bevel=.05):
        # Closed section with no co-located vertices at the axis.
        vs=[];fs=[];rings=[]
        for r,z in outline:
            if r<1.e-6:rings.append([len(vs)]*n);vs.append((0,0,z))
            else:
                rings.append(list(range(len(vs),len(vs)+n)))
                vs.extend([(r*cos(tau*i/n),r*sin(tau*i/n),z) for i in range(n)])
        for ring,up in zip(rings,rings[1:]+rings[:1]):
            for i in range(n):
                j=(i+1)%n
                face=list(dict.fromkeys((ring[i],ring[j],up[j],up[i])))
                if len(face)>2:fs.append(face)
        ob=cad.build_mesh(self.p,name,vs,fs,m,True,bevel)
        ob.data.set_sharp_from_angle(angle=radians(36))
        return ob
    def sweep(self,name,section,m,n,sharp=33,materials=None):
        vs=[];fs=[]
        for i in range(n):
            a=i*tau/n
            section_points=section(a)
            k=len(section_points)
            vs.extend([(*polar(a,r),z) for r,z in section_points])
        for i in range(n):
            ii=i*k;jj=((i+1)%n)*k
            for j in range(k):
                nxt=(j+1)%k
                fs.append((ii+j,jj+j,jj+nxt,ii+nxt))
        ob=cad.build_mesh(self.p,name,vs,fs,m,True,0)
        if materials:
            for mat_id,(material,segments) in enumerate(materials,1):
                ob.data.materials.append(material)
                for f in ob.data.polygons:
                    if f.index%k in segments:f.material_index=mat_id
        ob.data.set_sharp_from_angle(angle=radians(sharp))
        return ob
    def ring(self,name,inner,outer,z0,z1,m,bevel=.065,a=0,span=tau,n=80):
        return cad.annulus_part(self.p,name,inner,outer,z0,z1,m,start=a,span=span,segments=n,bevel=bevel)
    def polygon(self,name,pts,a,z0,z1,m,bevel=.065):
        return cad.extrude_poly(self.p,name,[polar(a,*p) for p in pts],z0,z1,m,bevel)
    def dot(self,name,pos,r,z0,z1,m,n=28,bevel=.05):
        return cad.cyl_part(self.p,name,r,z0,z1,m,pos,bevel,n)
    def radial(self,name,a,r1,r2,w1,w2,z0,z1,m,bevel=.05,skew=0):
        return self.polygon(name,[(r1,-w1),(r2,skew-w2),(r2,skew+w2),(r1,w1)],a,z0,z1,m,bevel)

def smooth(x):
    x=min(max(0,x),1)
    return x*x*(3.-2.*x)
def ridge(t,flat,end,rounding=.4):
    q=(end-abs(t))/(end-flat)
    return (1.-rounding)*max(0.,min(1.,q))+rounding*smooth(q)
def ratchet(code):
    kind,h=code.split('-')
    metal=kind=='M'
    count=3 if metal else int(kind)
    lobes=max(1,count) if count else 2
    mid=int(h)/20
    # TOY profiles use different shoulders, shoulder widths and recesses for each tooth family.
    base,throw,flat,shoulder,slot={
        0:(16.0,.53,.46,.61,0),1:(15.2,4.36,.082,.46,.06),2:(15.25,3.49,.135,.42,.02),
        3:(15.52,3.10,.123,.54,.15),4:(15.12,3.16,.155,.50,.11),
        5:(15.35,2.77,.165,.64,.09),6:(15.6,2.33,.153,.62,.08),
        7:(15.94,1.63,.42,.72,.06),8:(15.42,1.93,.33,.67,.074),9:(16.11,1.02,.235,.69,.088)
    }[count]
    if h in ('55','65','85') and not metal:base+=.13;throw*=.965
    if metal:base,throw,flat,shoulder,slot=(16.3,2.11,.105,.56,.12)
    colour,core=RATCHETS[code].split()
    shell=mat('Tinted_shell',colour,.20,.04,.54)
    rim=mat('Glossy_edge',offset_colour(colour,.90,.093),.205,.065,.53)
    low=mat('Mould_shadow',offset_colour(colour,.61),.29,.055,.25)
    centre=mat('Lock_housing',core,.245,.035,.41)
    inner=mat('Lock_web',offset_colour(core,.8,.185),.21,.035,.5)
    underside=mat('Inner_wall',offset_colour(core,.55),.29,.07,.19)
    steel=mat('Brushed_steel','a5adbb',.28,.81,.12)
    dark=mat('Drive_recess','283140',.29,.62,.09)
    body=Mould()
    phase=-pi/2 if count==1 else pi/2
    def lobed(a):
        t=(((a-phase)*lobes/pi+1)%2)-1
        u=t+.055*sin(pi*t)-(.035 if count in (2,3,5,7) else 0)
        r=base+throw*ridge(u,flat,shoulder,.37)
        if count==0:r-=.26*ridge(t,.03,.105)
        if count==1:r=contact_radius(a-phase)
        if count in (2,5,7,8):r+=.21*ridge(abs(t)-.695,.04,.14,.18)
        if count==3 and not metal:r+=.44*ridge(t,.35,.88,.9)
        if count in (7,8,9):r-=(.08 if count==9 else .21)*ridge(t,.08,.157,.08)
        if h in ('55','65','85') and not metal:r-=.36*ridge(1-abs(t),.07,.20,.19)
        return r,ridge(u,flat*.85,shoulder,.50),ridge(u,flat*.53,flat*.85,.35)
    def skin(a):
        if count==1:return single_section(a,phase,mid)
        r,b,p=lobed(a)
        z=mid-.38+.43*b;zd=-mid+.12+.20*(1-b)
        inset=.22+.065*b
        # The V groove and the small step across the top of the tooth are cut into the profile.
        ledge=r-.18-p*slot
        return [(12.32,zd+.36),(12.73,zd),(r-1.03,zd),(r-.69,zd+.09),(r-.23,zd+.48),
               (r-.12,zd+.69),(r-.12,-.31),(r-inset-.15,-.20),(r-inset-.16,-.049),
               (r-.04,.085),(r,z-.87),(r-.085,z-.55),(ledge-.08,z-.28),(ledge-.55,z+.03),
               (ledge-.95,z+.09),(ledge-1.06,z-.065),(13.84,z-.23),(13.41,mid-.81),
               (12.62,mid-.81),(12.18,mid-.95),(12.15,-mid+.72)]
    body.sweep('Scalloped_contact_ring',skin,shell,360 if count==1 else max(lobes*56,336),13 if count==1 else 27,[(low,{6,7,8,15,16}),(rim,{2,3,11,12,13,19})])
    body.turn('Inner_sill',[(10.1,-mid+.85),(12.94,-mid+.71),(13.48,-mid+.98),(13.48,mid-.63),
                            (13.22,mid-.43),(10.33,mid-.48),(10.08,mid-.68)],low)
    body.ring('Aperture_lip',12.6,13.35,mid-.92,mid-.32,rim,.085)
    for i in range(lobes):
        a=phase+i*tau/lobes
        r=lobed(a)[0]
        w=pi/lobes*flat*12
        if count==1:
            insert(body,a,mid,shell,rim,low)
            continue
        if count==0:w=2.15
        w=min(3.45,w)
        if r>16.3:
            body.polygon('Crest_pad',[(13.41,-w),(r-1.36,-w*.58),(r-1.20,0),(r-1.35,w*.66),
                (13.41,w),(13.71,0)],a,mid-.85,lambda x,y:mid-.40+.31*(math.hypot(x,y)-13.4)/(r-14.38),rim,.065)
            body.radial('Pad_inlay',a,13.68,r-1.44,w*.44,w*.29,mid-.58,mid-.24,shell,.039)
        if not metal and r>16.18:
            shoulder_width=min(w*.75,1.92)
            body.radial('Lobe_window',a,13.59,r-1.30,shoulder_width*.88,shoulder_width*.68,mid-.57,mid+.03,low,.062)
            body.radial('Lobe_key',a,13.67,r-1.39,shoulder_width*.73,shoulder_width*.50,mid-.39,mid+.095,shell,.05)
            body.radial('Key_line',a,r-1.78,r-1.50,shoulder_width*.42,shoulder_width*.42,mid-.16,mid+.16,rim,.048)
        for sign in (-1,1):
            angle=a+sign*(min(.27,1.17/lobes))
            drift=.115*sign
            body.radial('Lower_gusset',angle,11.79,max(13.85,lobed(angle)[0]-1.0),.26,.17,-mid-.04,-mid+.91,rim,.064,drift)
    # Hollow, stepped socket with opposed catches and a pair of guide keys.
    top=mid+2.38
    body.turn('Bore',[(4.42,-mid-.24),(4.42,top-.49),(4.82,top-.05),(5.19,top-.05),(5.39,top-.27),(5.55,mid+.31),
                (6.45,mid-.17),(9.41,mid-.53),(9.45,-mid+.32),(7.74,-mid+.1),(7.24,-mid-.24)],centre,112,.055)
    body.turn('Reinforcement',[(7.27,-mid+.17),(10.75,-mid+.13),(11.03,-mid+.44),(11.03,mid-.44),
                (10.73,mid-.13),(7.85,mid-.21),(7.64,mid-.38)],centre,112,.065)
    body.ring('Track',5.72,9.05,mid-.49,mid-.09,underside,.05)
    body.ring('Socket_rim',5.35,5.83,mid-.23,mid+.35,inner,.065)
    body.ring('Raised_race',8.71,9.34,mid-.27,mid+.47,inner,.075)
    body.ring('Return_sill',5.23,6.08,-mid-.52,-mid-.15,inner,.064)
    body.ring('Return_track',7.56,9.65,-mid-.27,-mid+.22,underside,.09)
    body.ring('Return_edge',9.14,9.78,-mid-.39,-mid+.34,centre,.06)
    if metal:
        body.turn('Metal_weight',[(10.57,mid-1.42),(13.81,mid-1.42),(13.86,mid-.25),(13.56,mid+.15),
            (10.85,mid+.15),(10.57,mid-.12)],steel,120,.048)
        for i in range(3):
            a=pi/2+i*tau/3
            body.ring('Weight_rebate',11.05,13.28,mid+.06,mid+.18,dark,.035,a-.03,.06,4)
            body.ring('Weight_facet',11.18,13.14,mid+.07,mid+.24,steel,.062,a+.04,1.99,44)
            body.radial('Index_mark',a+.17,11.63,12.75,.14,.22,mid+.21,mid+.285,dark,.028,.3)
        body.ring('Metal_weight_back',10.65,13.7,-mid-.13,-mid+.97,steel,.07)
    for i in range(12):
        a=tau*i/12
        body.radial('Tapered_web',a,5.46,8.95,.17,.305,mid-.32,mid+.51 if i%3 else mid+.84,inner,.053,.17)
        body.radial('Rear_web',a,6.02,8.82,.14,.24,-mid-.34,-mid+.28,centre,.045)
        if i%3:
            body.ring('Track_stop',9.63,10.72,mid-.42,mid+.06,inner,.06,a,.37,11)
            if not metal:body.ring('Frosted_inset',11.14,12.54,mid-.62,mid-.26,rim,.063,a,.34,11)
    for i in (0,1):
        a=i*pi
        body.polygon('Quarter_turn_lug',[(5.1,-2.13),(8.15,-2.38),(10.13,-2.04),(10.49,1.58),
            (9.98,2.06),(5.12,2.13)],a,mid+.14,top-.35,centre,.21)
        body.radial('Clip',a,5.87,9.88,1.56,1.26,top-.91,top-.17,inner,.115)
        body.radial('Bore_detent',a+pi/2,3.82,4.87,.48,.72,-mid*.58,mid*.65,inner,.082)
        a+=pi/2
        if metal:continue
        # Four-sided snap housings, with recessed stainless drive heads.
        xy=polar(a,11.34)
        for z,sign in [(mid,1),(-mid,-1)]:
            a0,a1=sorted((z-sign*.86,z+sign*.34))
            body.polygon('Bolt_seat',[(9.05,-1.38),(9.74,-2.10),(12.72,-2.03),(13.25,-1.34),(13.25,1.34),
                (12.72,2.03),(9.74,2.1),(9.05,1.38)],a,a0,a1,shell,.155)
            z0,z1=sorted((z+sign*.13,z+sign*.56))
            body.dot('Pilot',xy,1.38,z0,z1,low)
            z0,z1=sorted((z+sign*.29,z+sign*.62))
            body.dot('Drive',xy,1.06,z0,z1,steel,32,.072)
            for k in range(3):
                ang=a+tau*k/3.
                pts=[(xy[0]+x*cos(ang)-y*sin(ang),xy[1]+x*sin(ang)+y*cos(ang)) for x,y in [(-.07,-.11),(.7,-.15),(.74,.1),(-.07,.11)]]
                body.polygon('Y_recess',pts,0,*sorted([z+sign*.549,z+sign*.65]),dark,.022)
    return dict(profile='metal' if metal else 'faceted-single' if count==1 else 'polymer',lobes=count,height=int(h)/10)
def refine(job,folder):
    if job['category']=='ratchet':return ratchet(job['code'])
    if job['category']=='bit':
        from bits import bit
        return bit(job['code'])
    raise ValueError(job['category'])
