"""Part silhouettes, pinions, flange and tip forms for the open catalog."""
from studio import *
from parts import Mould, polar, offset_colour, ridge

# colors in shaft, gear, contact order. Codes with one color are a single molding.
COLOURS={
 'A':'47c8da','B':'f9d941','BS':'49723b','C':'2941b7','D':'547473','DB':'483d3c 203879 203879',
 'DS':'e5f435','E':'493d9b','F':'1459ba','FB':'91d935','FF':'0078be','G':'f37334 f37334 f0dceb',
 'GB':'efc72e','GF':'232330','GN':'e5d64b','GP':'c342cd','GR':'eae8ef','GU':'721b6c','H':'278dec',
 'HN':'73236a','HT':'cb214c','I':'554a43 f39609 f39609','J':'8644b3','K':'153957','L':'f3e485',
 'LC':'234aa4','LF':'7043bb','LO':'009c90','LP':'b7081a','LR':'ffdd19','M':'884493 884493 12af9a',
 'MN':'323641 333740 b5c2cb','MO':'f77815 f77815 bfc5d5','MT':'b70d13 b70d13 c0c9cf','N':'27b853',
 'NR':'e3e329','O':'fa7b48','OP':'303849 903654 e8ecfc','P':'c72147','Q':'4cc6eb','R':'222125',
 'RA':'12549f 12549f c51917','S':'d5c355 60dbea 60dbea','T':'e53344','TK':'bc124e e7e1ef e7e1ef',
 'TP':'71469a','TR':'ad1c3a c30e38 d9e4ff','U':'8c2544','UF':'f4eff6','UN':'677f73',
 'V':'272630 ab1216 ab1216','W':'223346','WB':'e667c1','WW':'17b8bb','Y':'ffa524','Z':'ea5f13'}

def point_sphere(form,name,x,y,z,r,m):
    # Rounded contact and molded dots, split at the equator only for specific ball caps.
    profile=[(r*cos(t),z+r*sin(t)) for t in np.linspace(-pi/2,pi/2,17)]
    ob=form.turn(name,profile,m,32 if r<.55 else 48,0)
    if x or y:ob.data.transform(Matrix.Translation((x,y,0)))
    return ob

def spindle(b,shaft,lip,shadow,wide,code):
    rb=4.21 if wide else 3.48
    top=13.2; stop=7.96 if wide else 4.67
    b.turn('Hollow_stem',[(0,.36),(3.27,.36),(3.39,1.13),(3.36,top-.32),(3.18,top-.07),
               (2.96,top),(2.53,top),(2.37,top-.15),(2.37,10.8),(0,10.8)],shaft,80,.056)
    b.turn('Locking_band',[(3.07,3.94),(rb-.11,3.94),(rb,4.12),(rb,stop-.19),
        (rb-.11,stop-.06),(3.31,stop+.15),(3.11,stop+.15)],shaft,80,.05)
    b.ring('Locking_lip',3.15,rb+.028,3.82,4.17,lip,.045)
    b.ring('Internal_step',2.09,2.49,10.81,11.15,shadow,.064)
    b.ring('Stem_edge',2.38,2.78,12.95,13.198,lip,.035)
    # Opposed keys on the shaft have an eased lead-in and a flat stop.
    for i in range(2):
        a=i*pi
        b.polygon('Shaft_key',[(3.14,-.57),(3.73,-.52),(3.9,-.30),(3.9,.30),(3.73,.52),(3.14,.57)],a,
              stop-.025,lambda x,y:13.03-.63*max(0,math.hypot(x,y)-3.52),shaft,.083)
        b.radial('Internal_spline',a+pi/2,2.08,2.5,.21,.25,10.98,12.65,shaft,.045)
    # Triangular lock seats between the bearing band and the flange.
    for i in range(8):
        a=tau*i/8
        b.polygon('Castellation',[(3.13,-1.14),(3.91,-.43),(3.99,.38),(3.13,1.14)],a,
               1.04,lambda x,y:3.91-.9*abs(-x*sin(a)+y*cos(a)),shaft,.055)
    b.ring('Neck',3.13,3.61,.74,1.39,shadow,.042)

def flange(b,code,m,lip,shade):
    if code in ('DB','DS'):
        r=12.48 if code=='DB' else 11.1
        n=4 if code=='DB' else 8
        b.turn('Wheel_rim',[(r-1.92,-.94),(r-1.61,-1.29),(r-.45,-1.3),(r-.12,-1.01),(r,.00),
            (r-.22,.67),(r-.64,.93),(r-1.48,.95),(r-1.97,.38)],m,112,.093)
        b.ring('Crown',r-1.33,r-.66,.79,1.015,lip,.056)
        b.turn('Wheel_hub',[(0,-1.86),(5.8,-1.86),(6.68,-1.52),(6.77,-1.14),(6.6,.78),(5.75,1.1),(0,1.1)],m)
        for i in range(n):
            a=tau*i/n
            d=.29 if n==4 else .16
            b.polygon('Beveled_spoke',[(5.89,-d*6),(7.14,-d*4.7),(r-2.6,-d*4.8),(r-1.52,-d*7.9),
                      (r-1.36,d*7.6),(r-2.47,d*4.09),(7.53,d*3.95),(6.04,d*6.72)],a,-1.09,.67,m,.174)
        return
    if code=='E':
        b.turn('Elevate_skirt',[(0,-6.88),(6.22,-6.88),(9.66,-6.76),(10.02,-6.51),(11.22,-4.84),
               (11.27,-3.91),(10.13,-2.42),(9.78,-2.23),(5.20,-2.23),(4.07,-1.87),(4.07,1.34),(0,1.34)],m,112,.137)
        b.ring('Skirt_edge',10.81,11.28,-4.44,-3.97,lip,.062)
        b.ring('Pivot_step',3.37,4.68,-.32,.31,lip,.071)
        b.ring('Inner_ring',4.0,6.52,-2.45,-2.04,lip,.077)
        return
    if code in ('OP','TR'):
        outer=mat('Integrated_housing','26334a' if code=='OP' else '9a102d',.225,.11,.45)
        crown=mat('Crown','ca9a39' if code=='OP' else 'ebf2fc',.255,.56 if code=='OP' else .052,.26)
        bevel=mat('Crown_edge','e9be5e' if code=='OP' else 'bfcfe4',.231,.40 if code=='OP' else .06,.35)
        d=3 if code=='TR' else 5
        # Inline ratchet housing. The pinion sits in its own circular seat.
        def edge(a):
            r=15.64+1.42*ridge(((a*d+pi)%tau-pi)/pi,.19,.60,.3)
            return [(3.65,-4.35),(r-1.55,-4.35),(r-.42,-3.74),(r,-3.05),(r,-.63),
               (r-.35,-.32),(r-.35,.08),(r,.47),(r,2.88),(r-.43,3.23),(11,3.56),(3.65,3.56)]
        b.sweep('Integrated_ratchet',edge,outer,d*68,28,[(shade,{4,5})])
        b.turn('Inline_crown',[(4.12,-4.19),(4.64,-6.33),(7.43,-6.33),(8.22,-6.01),
               (8.53,-5.46),(10.61,-5.4),(11.73,-4.71),(11.74,-3.96)],crown,112,.12)
        b.ring('Spindle_bushing',5.34,7.26,-6.65,-6.12,bevel,.094)
        b.ring('Inline_hub',3.51,8.93,3.32,4.12,crown,.09)
        # The opposing face exposes the socket, annular returns and recessed cam stops.
        b.ring('Lock_track',8.24,13.43,3.16,3.64,mat('Inner_inlay','131d2c' if code=='OP' else '711433',.28,.09,.23),.069)
        b.ring('Housing_edge',12.86,13.86,3.11,3.81,outer,.084)
        b.ring('Guide_ring',8.56,9.05,3.44,4.13,bevel,.079)
        for i in range(12):
            a=i*tau/12
            b.ring('Cavity_scallop',9.32,12.57,3.39,3.81,outer,.086,a+.043,.409,10)
            b.radial('Inset_fin',a,8.72,12.9,.13,.29,3.41,4.04,outer,.074,.25)
            if i%6==3:
                xy=polar(a+.22,11.13)
                b.dot('Lock_socket',xy,1.16,3.59,4.11,outer,28,.11)
                b.dot('Lock_button',xy,.76,4.04,4.17,bevel,24,.046)
        for i in range(d):
            a=i*tau/d
            if code=='TR':
                b.polygon('Pearl_plate',[(8.32,-7.51),(12.83,-6.05),(14.86,-4.63),(15.39,1.45),
                   (14.82,5.61),(10.4,8.93),(7.32,6.65)],a,-5.36,-3.55,crown,.20)
                b.radial('Plate_rib',a+.22,8.75,15.66,1.36,1.02,-5.74,-3.91,bevel,.135,.74)
                for k in (-1,1):
                    b.ring('Inlaid_stripe',15.19,15.84,-3.02,-.79,crown,.078,a+.89+k*.078,.094,8)
            else:
                b.ring('Gold_retainer',10.64,12.19,-4.89,-3.39,bevel,.13,a,.94,24)
                b.ring('Rim_pad',13.15,15.54,-4.74,-2.87,outer,.14,a+.08,.89,26)
        return
    if code in ('Y','TK','LR','LP','UF','TP','K','RA','I'):
        cnt=3 if code!='Y' else 5
        def profile(a):
            peak=ridge(((a*cnt+pi)%tau-pi)/pi,.215,.56,.08)
            r=(8.71+2.08*peak if code=='Y' else (7.31+.72*peak))
            if code=='RA':r=9.66
            return [(2.86,-1.26),(r-.59,-1.26),(r-.19,-1.05),(r,-.73),(r,.71),
                   (r-.39,1.10),(4.18,1.10),(4.02,.85),(2.86,.85)]
        b.sweep('Profiled_flange',profile,m,180,26,[(lip,{1,4})])
        if code=='Y':
            for i in range(5):
                b.radial('Cover_flute',i*tau/5,6.03,9.66,.59,.24,-1.69,-1.02,lip,.071)
        return
    r=6.37 if code in ('M','J','GF','GB','GN','GP','GU') else 7.63
    b.turn('Flange',[(0,-1.42),(r-.72,-1.42),(r-.31,-1.25),(r,-.95),(r,.53),
           (r-.24,.86),(r-.53,1.07),(4.28,1.07),(4.02,1.26),(0,1.26)],m,88,.082)
    b.ring('Rolled_edge',r-.27,r+.03,-.69,-.42,lip,.036)
    b.ring('Flange_recess',4.63,r-.89,.91,1.083,shade,.052)
    b.ring('Return_bead',r-1.42,r-.60,1.04,1.18,m,.055)
    if code in ('FF','FB'):
        b.ring('Floating_joint',3.38,4.87,1.12,1.84,lip,.086)

def gear(b,code,n,sub,metal,front,lip,shade):
    # Cross sections along the gear. The root, shoulder, land and exit have distinct radii.
    z0=-1.17
    if code=='E':z0=-6.66
    if code in ('TR','OP'):z0=-5.89
    z1=sub
    narrow=code in ('W','GR','GN','GF','NR','LR','R','BS','O','T','HT','LO')
    last=3.93 if narrow else 4.78
    if code in ('A','J','M','Y','L','Z','E','G','I','RA','H'):last=5.23
    if code in ('DB','DS','S','FB','D','N','HN','UN','MN','MO'):last=4.26
    if code=='W':last=3.13
    if code in ('TR','OP'):last=4.92
    if code=='Q':last=4.08
    root=3.29 if narrow else 3.74
    tip=min(last-.43,root+.13)
    peak=6.05 if code!='Y' else 7.04
    if code in ('TR','OP'):peak=5.84
    if code in ('M','J','GF','GN','GP','GU','GB'):peak=6.03
    if code=='RA':peak=6.88
    if code=='W':peak=5.38
    twist={'C':-.117,'V':.134,'LC':-.155,'WW':.213,'TP':.066,'K':-.075}.get(code,0)
    # A stepped taper, instead of a cylinder with a flat end.
    b.turn('Pinion_root',[(0,z1+.09),(tip-.12,z1+.09),(tip+.12,z1+.34),(root+.04,z0-.63),
         (root+.33,z0-.28),(4.63,z0+.05),(4.68,z0+.5),(0,z0+.5)],front,80,.071)
    vs=[];fs=[]
    for i in range(n):
        a=i*tau/n; prev=None
        for u,rad,w in [(0,peak+.04,.95),(.092,peak,1),(.64,peak-.16,1),(.78,peak-.36,.98),(.96,last+.20,.80),(1,last,.52)]:
            cy=z0+(z1-z0)*u
            rootr=root+(tip-root)*u-.29
            # Broad base, beveled tooth land and twin flanks.
            p=a+twist*u
            mid=(1.03 if n<=12 else .86)*w
            cross=[(rootr,-mid*.78),(rad-.29,-mid*.56),(rad,-mid*.34),(rad,mid*.34),
                   (rad-.29,mid*.56),(rootr,mid*.78)]
            idx=len(vs);vs.extend([(*polar(p,x,y),cy) for x,y in cross])
            if prev is None:fs.append(tuple(range(idx,idx+6)))
            else:
                for j in range(6):
                    j2=(j+1)%6;fs.append((prev+j,prev+j2,idx+j2,idx+j))
            prev=idx
        fs.append(tuple(reversed(range(prev,prev+6))))
    ob=cad.build_mesh(b.p,'Tapered_pinion',vs,fs,front,True,.059)
    ob.data.set_sharp_from_angle(angle=radians(28))
    b.ring('Tooth_root',root-.61,root+.43,z0-.41,z0+.26,shade,.064)
    b.ring('Tip_seat',min(tip-.54,2.65),last-.09,z1-.24,z1+.38,lip,.083)
    return last

def contact(b,code,z0,z,m,lip,shade,tip,rad):
    # z0 = gear exit. z = lowest point of the finished tip, in the same frame.
    dz=z0-z
    if code in ('B','FB','WB','GB','O','LO','MO','G','DB','DS','OP','TR','S','D','NR'):
        r={'B':3.31,'FB':3.76,'WB':4.45,'GB':3.51,'O':2.59,'LO':2.68,'MO':2.7,'G':2.82,
           'DB':3.81,'DS':3.54,'OP':1.82,'TR':1.59,'S':1.64,'D':3.41,'NR':2.45}[code]
        if code in ('TR','OP','G','MO','NR'):
            b.turn('Bearing_case',[(0,z0+.27),(rad-.24,z0+.27),(rad-.31,z+.88),(r+.13,z+.70),
               (r-.08,z+1.41),(0,z+1.41)],m,88,.094)
        if code in ('FB','DB','DS'):
            b.ring('Pivot',2.10,rad-.12,z0-.42,z0+.28,shade,.075)
        radius_z=min(r,dz*.92)
        profile=[(r*cos(t),z+radius_z*(1+sin(t))) for t in np.linspace(-pi/2,0,17)]
        profile+=[(r+.12,z0-.05),(max(r+.2,rad-.28),z0+.31),(0,z0+.31)]
        if code in ('OP','TR','MO','G'):
            profile=profile[:-3]+[(r-.1,z0+.18),(0,z0+.18)]
        b.turn('Rolling_cap',profile,tip,76,.036)
        if code=='D':
            for j,(n,a) in enumerate([(1,0),(7,.33),(13,.68),(18,1.01)]):
                for i in range(n):
                    t=tau*(i+.5*(j%2))/n
                    x,y=polar(t,r*sin(a))
                    point_sphere(b,'Dimples',x,y,z+radius_z*(1-cos(a))+.055,.325,lip)
        if code=='NR':
            b.ring('Raised_point',1.86,2.77,z+.76,z+1.16,lip,.085)
        return
    if code in ('N','HN','UN','GN','MN','BS','W'):
        widths={'N':.37,'HN':.43,'UN':.39,'GN':.32,'MN':.35,'W':.51,'BS':1.78}
        r=widths[code]
        if code=='BS':
            b.ring('Spring_cuff',1.8,3.51,z0-1.7,z0+.34,shade,.095)
            b.turn('Bound_contact',[(0,z),(r-.36,z),(2.34,z+.28),(2.45,z+.66),(2.49,z0),(0,z0)],tip,60,.105)
        else:
            profile=[(0,z),(r,z+.15),(r+.51,z+.61),(rad-.68,z0-.94),(rad-.36,z0+.03),(rad-.39,z0+.26),(0,z0+.26)]
            ob=b.turn('Conical_point',profile,tip,12 if code in ('W','UN','GN') else 76,.045)
            if code=='W':
                for v in ob.data.vertices:v.co.y*=.52+.48*min(1,(v.co.z-z)/dz)
                ob.data.update()
            if code=='MN':b.ring('Tip_bezel',2.7,4.11,z0-.49,z0+.31,shade,.06)
        return
    if code in ('C','LC','V','WW'):
        n=5 if code!='WW' else 4
        sign=-1 if code in ('C','LC') else 1
        def fluted(a):
            u=((sign*a*n+pi)%tau)/tau
            tooth=.06+.94*(u/.77 if u<=.77 else (1-u)/.23)
            r=2.4+1.03*tooth
            return [(0.63,z0+.14),(r+.08,z0+.18),(r+.06,z+.33),(r-.05,z+.065),
                   (r-.22,z),(r-.48,z),(r-.55,z+.36),(.64,z+.36)]
        b.turn('Groove_floor',[(0,z+.27),(2.53,z+.27),(2.51,z0+.15),(0,z0+.15)],m,68,.055)
        b.sweep('Swirl_edges',fluted,tip,n*24,23,[(lip,{2,3})])
        for i in range(n):
            b.radial('Swirl_blade',i*tau/n,.42,2.47,.23,.18,z+.043,z+.73,tip,.044,.58*sign)
        return
    if code=='H':
        b.ring('Hex_socket',3.45,4.26,z,z0+.25,tip,.073,n=6)
        b.dot('Hex_floor',(0,0),3.72,z+.75,z0+.16,shade,6,.06)
        for i in range(6):b.radial('Hex_rib',i*tau/6,.0,3.92,.20,.24,z+.19,z0+.06,tip,.036)
        return
    if code=='Q':
        ob=b.turn('Eccentric_flat',[(0,z),(2.63,z),(2.9,z+.27),(3.04,z0-.37),(3.7,z0+.16),(0,z0+.16)],tip,72,.07)
        for v in ob.data.vertices:
            u=max(0.,min(1.,(z0-v.co.z)/dz))
            v.co.z+=u*(v.co.x*.225+.59)
            v.co.x+=u*1.11
        ob.data.update()
        return
    if code in ('T','HT','MT','TP','TK','Y','Z','L','I','RA','U','GU','M','P','LP','GP','J','K','F','LF','UF','FF','GF','GR','R','LR','A','E'):
        r={'T':2.79,'HT':2.84,'MT':2.92,'TP':3.07,'TK':3.02,'Y':5.69,'Z':4.87,'L':4.81,
           'I':4.90,'RA':4.79,'U':3.61,'GU':3.72,'M':3.10,'P':3.42,'LP':3.49,'GP':3.52,
           'J':1.83,'K':3.48,'F':3.64,'LF':3.65,'UF':3.71,'FF':3.74,'GF':3.79,
           'GR':2.77,'R':2.58,'LR':2.71,'A':4.27,'E':3.33}[code]
        pin=code in ('U','GU','P','LP','GP','M','TP','Z')
        recess=code in ('T','HT','MT','TP','FF','F','A','LF','GF','UF','J','K','E','I','M','P','U','GU','LP','GP','Z','L','Y','TK')
        taper=code in ('T','HT','MT','TK','TP','GR','GF','GU','A')
        rbore= .73 if code in ('MT','J','K') else .49*r
        depth=min(.72,dz*.59) if recess else 0
        t=z+(.34 if pin else 0.)
        shoulder=max(r+.16,rad-.48) if taper else r+.18
        profile=[(0,t+depth)]
        if depth:profile.extend([(rbore-.13,t+depth),(rbore,t+.087)])
        profile += [(r-.32,t),(r-.055,t+.23),(r,t+.42),(shoulder,z0-.23),(rad-.28,z0+.17),(0,z0+.17)]
        n=6 if code=='K' else 72
        b.turn('Landing_profile',profile,tip,n,.052)
        if pin:
            col=m if code=='M' else lip if code!='Z' else m
            b.turn('Center_point',[(0,z),(.48,z),(.91,z+.25),(min(1.2,rbore-.15),t+depth+.29),(0,t+depth+.29)],col,48,.073)
        if code in ('L','Z','Y'):
            b.ring('Level_step',r*.47,r*.75,t-.094,t+.23,lip,.062)
            b.ring('Level_shoulder',r-.17,r+.11,t+.62,z0-.05,lip,.043)
        if code=='I':
            b.radial('Impact_bar',.27,0,r-1.09,.53,.51,z+.12,z+.87,m,.06)
            b.radial('Impact_bar',.27+pi,0,r-1.09,.53,.51,z+.12,z+.87,m,.06)
            for i in range(9):b.radial('Impact_pad',tau*i/9,r-.86,r+.18,.64,.44,z+.16,z0-.26,lip,.09)
        if code=='RA':b.ring('Rubber_land',r-.14,r+.07,z+.36,z+.94,tip,.064)
        if code=='E':b.ring('Axial_disc',r-.36,r+.46,z+.26,z+.78,lip,.063)
        if code=='FF':b.ring('Free_race',2.79,r+.14,z0-.52,z0+.19,shade,.077)
        return
    raise KeyError(code)

def bit(code):
    style,n,height,burst,col,metal=tier1.BIT_SPECS[code]
    colours=COLOURS[code].split()
    c0,c1,c2=colours*3 if len(colours)==1 else colours
    b=Mould()
    shaft=mat('Stem_'+code,c0,.241,.035,.42)
    body=mat('Polymer_'+code,c1,.21,.04,.52)
    lip=mat('Edge_'+code,offset_colour(c1,.91,.074),.216,.055,.4)
    shade=mat('Recess_'+code,offset_colour(c1,.77),.261,.072,.25)
    tip=mat('Contact_'+code,c2,.18 if metal else .59 if code=='RA' else .265,.84 if metal else .025,.13 if metal else .31)
    if code not in ('OP','TR'):
        spindle(b,shaft,mat('Stem_lip',offset_colour(c0,.91,.061),.248,.05,.36),mat('Bore',offset_colour(c0,.55),.3,.025,.12),burst=='wide',code)
    else:
        b.turn('Integrated_socket',[(3.6,.68),(6.13,.68),(6.13,5.01),(5.66,5.47),(4.76,5.47),(4.41,5.18),(4.41,2.8),(3.6,2.3)],shaft,88,.096)
        for i in (0,1):b.radial('Integrated_catch',i*pi,5.38,9.25,1.83,1.48,3.73,5.43,shaft,.15)
    flange(b,code,body,lip,shade)
    z=-13.-{'under':-2,'low':-1.2,'std':0,'high':1.6}[height]
    dist={'B':3.77,'D':3.56,'DB':4.1,'DS':3.81,'E':1.65,'FB':4.18,'G':3.82,'GB':3.78,'GR':2.13,'GF':1.65,
          'H':2.43,'MN':3.88,'MO':3.09,'N':4.49,'HN':5.18,'UN':3.6,'GN':3.82,'W':3.41,'Q':3.61,
          'OP':2.75,'TR':2.45,'R':4.56,'LR':3.94,'L':2.17,'Y':2.31,'Z':2.54,'I':3.25,'RA':2.65,
          'M':2.21,'J':2.79,'O':3.69,'LO':3.23,'S':3.77,'WB':4.66,'WW':2.7}.get(code,3.36)
    z0=z+dist
    rad=gear(b,code,n,z0,metal,body,lip,shade)
    contact(b,code,z0,z,body,lip,shade,tip,rad)
    return dict(profile=style,code=code,teeth=n,burst=burst,height=height,tipMetal=metal)
