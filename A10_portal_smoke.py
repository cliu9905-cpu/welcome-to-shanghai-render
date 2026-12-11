"""Procedural Lujiazui hero architecture. X east, Y north, Z up. Units: metres.
No image textures, linked content, operators, selections, external scene dependencies.
The SWFC deck is commonly quoted at 474 m; the geometric opening is artist-adjusted to
give the single camera run a physically empty passage at the commissioned datum.
Blender 4.x; build_towers({'center':(x,y), 'swfc':..., 'jinmao':..., 'pearl':...}).
"""
import bpy
import math as m
import random
from mathutils import Vector
from math import sin,cos,pi
T=2*pi
# nominal switches in seconds, in edit order
HERO_LIGHT_BEATS={'swfc':7.5,'center':7.5+60/128,'jinmao':7.5+120/128,'pearl':7.5+180/128}
APERTURE={'u':(.70710678,.70710678),'v':(-.70710678,.70710678),'height':474.,'bottom':442.,'bridge':480.}
def ramp(sock,seq):
    for f,x in seq:
        sock.default_value=x;sock.keyframe_insert(data_path='default_value',frame=f)
def material(name,col,metal=.25,rough=.38,light=None,strength=0.,beat=None,modulate=None):
    mt=bpy.data.materials.new('SH.Hero.'+name);mt.diffuse_color=(*col,1);mt.use_nodes=True
    p=mt.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    if light is not None:
        p.inputs['Emission Color'].default_value=(*light,1);ss=p.inputs['Emission Strength'];ss.default_value=strength
        if beat is not None:
            f=1+beat*60;seq=[(1.,strength*.075),(f-1,strength*.075),(f+2,strength*.96),(f+7,strength*1.13),(f+18,strength)]
            if modulate: seq+=modulate
            ramp(ss,seq)
            mt['heroLightStart']=beat
        mt['lightColor']=list(light);mt['lightStrength']=strength
    return mt
def palette(st):
    beat=HERO_LIGHT_BEATS[st];s=st+' / '
    def mt(n,c,met=.25,r=.35,e=None,k=0,beatkey=None,mod=None):
        return material(s+n,c,met,r,e,k,beatkey,mod)
    p={
      'glass':mt('glass • mineral blue',(.037,.105,.162),.56,.215,(.019,.066,.115),.27),
      'shadow':mt('glass • reflected indigo',(.017,.048,.089),.48,.27,(.026,.048,.080),.18),
      'pale':mt('glass • reflected sky',(.092,.177,.217),.42,.24,(.055,.122,.157),.22),
      'cap':mt('mechanical graphite',(.045,.071,.088),.48,.42,(.035,.065,.097),.11),
      'concrete':mt('architectural concrete',(.24,.265,.29),.18,.53,(.085,.12,.17),.23),
      'rail':mt('anodized mullions',(.20,.28,.31),.66,.29,(.071,.117,.157),.20),
      'darkmetal':mt('shadow mullions',(.058,.087,.115),.62,.26,(.035,.056,.079),.13),
      'w0':mt('office • unoccupied',(.041,.075,.096),.38,.29,(.043,.105,.137),.36,beat),
      'w1':mt('office • cool glass',(.17,.29,.32),.27,.29,(.29,.53,.64),.94,beat),
      'w2':mt('office • soft pearl',(.35,.40,.4),.22,.27,(.65,.76,.80),1.15,beat),
      'w3':mt('office • tungsten',(.40,.29,.20),.19,.32,(.82,.535,.29),.91,beat),
      'w4':mt('office • muted cyan',(.064,.17,.206),.29,.24,(.107,.31,.397),.80,beat),
      'edge':mt('architectural LED • cold white',(.39,.57,.62),.26,.25,(.70,.92,1),2.7,beat),
      'gold':mt('architectural LED • warm white',(.51,.385,.245),.29,.3,(1,.745,.47),1.7,beat),
    }
    if st=='pearl':
        for i,c in enumerate([(.17,.057,.109),(.248,.088,.176),(.12,.064,.133),(.23,.113,.159)]):
            p['pink'+str(i)]=mt('claret pearl glass '+str(i),c,.53,.29,tuple(j*.7 for j in c),.38)
        for i,c in enumerate([(.98,.38,.53),(.79,.43,.635),(.655,.60,.81),(.97,.72,.62)]):
            # Successive latitude bands breathe with 128 bpm, not the concrete support.
            f0=1+(HERO_LIGHT_BEATS[st]+.55)*60
            wave=[(f0+7.03*j,1.02+.67*(.50+.50*sin(j*.70+i*.76))) for j in range(51)]
            p['led'+str(i)]=mt('sphere LED course '+str(i),tuple(v*.45 for v in c),.26,.31,c,1.5,beat,wave)
    return p

class Mesh:
    def __init__(self,label,origin,col,materials):
        self.label=label; self.xy=origin;self.col=col;self.mats=list(materials.values());self.ids={k:self.mats.index(v) for k,v in materials.items()}; self.v=[];self.f=[];self.mi=[];self.smooth=[]
    def verts(self,points):
        a=len(self.v);self.v.extend(points);return a
    def push(self,ids,key,smooth=False):
        self.f.append(ids);self.mi.append(self.ids[key]);self.smooth.append(smooth)
    def poly(self,pts,key,smooth=False):
        a=self.verts(pts);self.push(tuple(range(a,a+len(pts))),key,smooth)
    def shell(self,rings,key,smooth=False,close=True):
        n=len(rings[0]);a=self.verts([p for row in rings for p in row])
        for j in range(len(rings)-1):
            for i in range(n):
                i1=(i+1)%n;self.push((a+j*n+i,a+j*n+i1,a+(j+1)*n+i1,a+(j+1)*n+i),key if isinstance(key,str) else key(j,i),smooth)
        if close:
            self.push(tuple(a+i for i in range(n-1,-1,-1)),key if isinstance(key,str) else key(0,0));self.push(tuple(a+(len(rings)-1)*n+i for i in range(n)),key if isinstance(key,str) else key(len(rings)-2,0))
    def pipe(self,p,q,r,key,sides=6,r2=None):
        a,b=Vector(p),Vector(q); d=b-a
        if d.length<.0001:return
        d.normalize();u=d.cross(Vector((0,0,1)) if abs(d.z)<.96 else Vector((0,1,0))).normalized();v=d.cross(u)
        rs=[u*cos(T*i/sides)+v*sin(T*i/sides) for i in range(sides)]
        self.shell([[tuple(a+w*r) for w in rs],[tuple(b+w*(r if r2 is None else r2)) for w in rs]],key,False)
    def disk(self,z1,z2,r1,r2,key,n=48,xy=(0,0)):
        self.shell([[(xy[0]+r*cos(i*T/n),xy[1]+r*sin(i*T/n),z) for i in range(n)] for z,r in ((z1,r1),(z2,r2))],key,True)
    def box(self,x,y,z,dx,dy,dz,key):
        self.shell([[(x+sx*dx/2,y+sy*dy/2,zz) for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]] for zz in [z,z+dz]],key)
    def finish(self):
        me=bpy.data.meshes.new(self.label);me.from_pydata(self.v,[],self.f);me.materials.clear()
        for mat in self.mats:me.materials.append(mat)
        me.polygons.foreach_set('material_index',self.mi);me.polygons.foreach_set('use_smooth',self.smooth);me.update()
        ob=bpy.data.objects.new(self.label,me);self.col.objects.link(ob);ob.location=(self.xy[0],self.xy[1],0);return ob
def lerp(a,b,t):return tuple(v+(w-v)*t for v,w in zip(a,b))
def base_ring(msh,z,s,r,mat):
    return msh.disk(z,z+.3,s,r,mat)
def window_id(f,b,seed=0):
    # Long continuous tenancies with curtains in adjacent panes; not uniform salt and pepper.
    def h(x,y,s):
        v=(x*73856093 ^ y*19349663 ^ s*83492791)&0xffffffff;v^=v>>13;v=(v*1274126177)&0xffffffff;return (v^(v>>16))/4294967296
    group=h(b//4,f//2,seed);office=h(b//5,f,seed+9);drop=h(b,f,seed+222)
    if group<.25 or office<.23 or drop<.13:return 'w0'
    if office>.81:return 'w3' if group>.45 else 'w1'
    return ('w1' if drop>.57 else 'w2') if group>.57 else 'w4'
def decorate_quad(B,points,key,fu0=.11,fu1=.86,fv0=.19,fv1=.73,off=.08):
    p,q,r,s=map(Vector,points);normal=(q-p).cross(s-p).normalized()*off
    def pnt(u,v):return tuple((p.lerp(q,u)).lerp(s.lerp(r,u),v)+normal)
    B.poly([pnt(fu0,fv0),pnt(fu1,fv0),pnt(fu1,fv1),pnt(fu0,fv1)],key)
def center(B):
    n=58;nf=125
    def xyz(z,ang,offs=0):
        h=min(1,max(0,z/632));a=ang+m.radians(-12+120*h)
        radius=(55.6*(.55**h))*(1+.137*cos(ang*3)-.034*cos(ang*6)+.026*sin(ang))+offs
        return (radius*cos(a),radius*sin(a),z)
    levels=[2.5+575*f/nf for f in range(nf+1)]
    rings=[[xyz(z,i*T/n) for i in range(n)] for z in levels]
    def tint(j,i):return ['glass','glass','pale','glass','shadow','shadow','glass','pale','glass'][int(((i/n+j/nf*.27)*9))%9]
    B.shell(rings,tint,False)
    for f in range(nf):
        for i in range(n):
            if (f%16 in [0,1] or f>=nf-2):continue
            k=(i+1)%n;p,q,r,s=rings[f][i],rings[f][k],rings[f+1][k],rings[f+1][i]
            decorate_quad(B,(p,q,r,s),window_id(f,i,13),.07,.91,.17,.74,.12)
            # shadowed clerestory band / uneven shades at the front of the inner skin
            if (i%5 in [1,4]) and (f%9<4):
                decorate_quad(B,(p,q,r,s),'pale',.08,.90,.74,.80,.14)
    # Actual vertical expansion ribs, glancing highlights and asymmetric crown.
    for i in range(n):
        a=i*T/n
        for f in range(0,nf,5):
            z=levels[f];zz=levels[min(nf,f+5)]
            B.pipe(xyz(z,a,.24),xyz(zz,a,.24),.29 if i%10==0 else .128,'rail' if i%4==0 else 'darkmetal',4)
    for f in [0,1,16,32,48,64,80,96,112,123,124]:
        z=levels[f]
        B.shell([[xyz(z+dz,i*T/n,.18) for i in range(n)] for dz in [0,.70]],'rail',False,False)
    # Crown has an open sky-lit lantern inside a helical glass parapet. Individual ribs leave views inward.
    def top(a):return 614.605+17*cos(a-.30) # maximum 632
    for i in range(n):
        a=i*T/n; b=(i+1)*T/n
        l=levels[-1]; z1=top(a);z2=top(b)
        if i%4!=1:
            B.poly([xyz(l,a,-1),xyz(l,b,-1),xyz(z2,b,-1),xyz(z1,a,-1)],'glass' if i%5 else 'shadow')
        B.pipe(xyz(l,a,.45),xyz(z1,a,.45),.36 if i%3==0 else .24,'rail',5)
        B.pipe(xyz(z1,a,.45),xyz(z2,b,.45),.46,'edge',6)
        if i%6==2:B.pipe(xyz(l,a,-.5),xyz(z2,b,-.5),.36,'rail',5)
    for i in [2,21,40]:
        a=i*T/n
        for f in range(0,120,3):
            z=levels[f];zz=levels[min(120,f+3)]
            B.pipe(xyz(z,a,1.05),xyz(zz,a,1.05),.49,'edge',6)
    B.disk(577,581,23,23,'cap');B.disk(581,591,19.5,18.7,'cap');B.disk(591,593,18.8,18.2,'rail')
    for i in range(18):
        a=T*i/18;B.pipe((17*cos(a),17*sin(a),581),(17*cos(a),17*sin(a),594),.24,'rail',5)
    B.disk(0,3,62,60,'rail',60)
def swfc(B):
    # Lower floor plate: chamfered square → elongated wedge. U axis along bridge.
    c=.70710678118655
    def P(u,v,z):return ((u-v)*c,(u+v)*c,z)
    def dims(z):
        t=z/492
        return 57-20*t, 46*(1-t)**1.24+7
    def ring(z,s=0):
        w,d=dims(z);w+=s;d+=s
        # narrow angled edge panels, giving iconic lensed wedge profile
        return [P(u,v,z) for u,v in [(-w,-d*.58),(-w*.76,-d),(w*.76,-d),(w,-d*.58),(w,d*.58),(w*.76,d),(-w*.76,d),(-w,d*.58)]]
    n=99;rings=[ring(442*i/n) for i in range(n+1)]
    for f in range(n):
        for i in range(8):
            p,q,r,s=rings[f][i],rings[f][(i+1)%8],rings[f+1][(i+1)%8],rings[f+1][i]
            B.poly((p,q,r,s),['shadow','glass','pale','pale','pale','glass','shadow','shadow'][i])
            width=(Vector(p)-Vector(q)).length;bays=max(1,round(width/4.10))
            for j in range(bays):
                a=j/bays;b=(j+1)/bays
                pp,qq,rr,ss=lerp(p,q,a),lerp(p,q,b),lerp(s,r,b),lerp(s,r,a)
                decorate_quad(B,(pp,qq,rr,ss),window_id(f,j+i*23,71),.055,.945,.22,.74,.075)
            if f%12==1:
                B.pipe(s,r,.22,'rail',4)
    for i in range(8):
        a=rings[0][i]
        for j in range(0,n,5):
            b=rings[min(n,j+5)][i];B.pipe(a,b,.53 if i%2 else .35,'edge' if i in (0,3,4,7) else 'rail',5);a=b
    # Crown sides and header are closed solids, not a black polygon decal. True hole through both facades.
    def beam(quad,key):
        lo=[P(u,-dims(z)[1],z) for u,z in quad];hi=[P(u,dims(z)[1],z) for u,z in quad]
        B.poly(lo[::-1],key);B.poly(hi,key)
        for j in range(4):B.poly([lo[j],lo[(j+1)%4],hi[(j+1)%4],hi[j]],'rail' if j==2 else key)
    for sign in [-1,1]:
        pts=[(sign*12.5,442),(sign*dims(442)[0],442),(sign*dims(480)[0],480),(sign*24,480)]
        beam(pts,'glass')
        for vsg in [-1,1]:
            B.pipe(P(sign*12.5,vsg*dims(442)[1],442),P(sign*24,vsg*dims(480)[1],480),.64,'edge',7)
            B.pipe(P(sign*dims(442)[0],vsg*dims(442)[1]*.7,442),P(sign*dims(480)[0],vsg*dims(480)[1]*.7,480),.55,'edge',7)
            for j in range(1,8):
                z=442+4.6*j;inn=12.5+(24-12.5)*(z-442)/38
                B.pipe(P(sign*(inn+1),vsg*(dims(z)[1]+.12),z),P(sign*(dims(z)[0]-1),vsg*(dims(z)[1]+.12),z),.18,'w1',5)
    beam([(-dims(480)[0],480),(dims(480)[0],480),(dims(492)[0],492),(-dims(492)[0],492)],'glass')
    for sign in [-1,1]:
        for z,w in [(442,12.5),(480,24),(491.48,dims(492)[0])]:
            B.pipe(P(-w,sign*dims(z)[1],z),P(w,sign*dims(z)[1],z),.52,'edge',7)
        for j in range(-16,17):
            B.pipe(P(j*2,sign*(dims(485)[1]+.1),483),P(j*2,sign*(dims(489)[1]+.1),489),.12,'rail',5)
    B.poly(ring(442)[::-1],'cap');B.poly(ring(.01),'cap')
def jinmao(B):
    # Chinese pagoda's progressively diminishing group heights, crossed by eight
    # outer supercolumns, setbacks and stainless cornices. Separate mast.
    ns=16
    def ring(z,r):
        # four wide front faces and recessed beveled corners
        f=.62;k=.90; a=[(-f,-1),(f,-1),(k,-k),(1,-f),(1,f),(k,k),(f,1),(-f,1),(-k,k),(-1,f),(-1,-f),(-k,-k)]
        yaw=m.radians(17);return [((x*cos(yaw)-y*sin(yaw))*r,(x*sin(yaw)+y*cos(yaw))*r,z) for x,y in a]
    # Wide shaft, then closely graduated shoulders. Pair geometry with visible buttresses.
    tiers=[(0,25,36),(25,102,33.5),(102,145,32.8),(145,180,31.7),(180,211,30.5),(211,238,29.1),(238,263,27.6),(263,286,25.8),(286,308,23.7),(308,327,21.4),(327,343,19.0),(343,357,16.4),(357,369,13.4),(369,378,10.3),(378,385,7.4),(385,391.2,4.7)]
    for j,(lo,hi,rad) in enumerate(tiers):
        count=max(1,round((hi-lo)/4.02)); h=(hi-lo)/count
        rings=[ring(lo+k*h,rad-.23*k/count) for k in range(count+1)]; sides=len(rings[0])
        B.shell(rings,lambda k,i:'pale' if i%3==2 else ('shadow' if i%3==1 else 'glass'))
        for k in range(count):
            for i in range(sides):
                p,q,r,s=rings[k][i],rings[k][(i+1)%sides],rings[k+1][(i+1)%sides],rings[k+1][i]
                bays=max(1,round((Vector(q)-Vector(p)).length/3.6))
                for b in range(bays):
                    a=b/bays;d=(b+1)/bays
                    decorate_quad(B,(lerp(p,q,a),lerp(p,q,d),lerp(s,r,d),lerp(s,r,a)),window_id(int(lo/4)+k,b+i*19,93),.09,.89,.16,.77,.095)
        B.shell([ring(hi-.87,rad+.4),ring(hi-.1,rad+.65),ring(hi+.04,rad+.22)],'rail',False,False)
        if j>3:B.shell([ring(hi-.80,rad+.45),ring(hi-.49,rad+.58)],'gold',False,False)
        for i in (0,1,3,4,6,7,9,10):
            B.pipe(rings[0][i],rings[-1][i],.55 if j<8 else .36,'rail',4)
            if j>4:B.pipe(ring(lo,rad+.34)[i],ring(hi-1,rad+.11)[i],.19,'edge',4)
        # A small series of aluminum mullions at the center of the wide faces.
        for fid in [0,3,6,9]:
            for s0 in [.21,.5,.79]:
                B.pipe(lerp(rings[0][fid],rings[0][fid+1],s0),lerp(rings[-1][fid],rings[-1][fid+1],s0),.22,'rail',5)
    for lo,hi,r0,r1 in [(390,396,4.4,3.4),(396,400,3.4,1.8),(400,403,1.8,1.35),(403,409,1.15,.72),(409,420.5,.69,.18)]:
        B.disk(lo,hi,r0,r1,'rail' if lo<396 else 'w2',12)
    for i in range(4):
        a=(i+.5)*pi/2
        B.pipe((10.2*cos(a),10.2*sin(a),369),(1.1*cos(a),1.1*sin(a),397),.48,'rail',5)
    B.disk(0,1.2,52,51,'cap',48)
def pearl(B):
    # Elevators and colonnades deliberately dark non-emissive steel/concrete,
    # sphere diagrid, observation windows & discrete latitude LED tracks lit.
    def sphere(name,xy,z,r,n=42,lat=20,big=True):
        def xyz(phi,theta,offs=0):
            return (xy[0]+(r+offs)*cos(phi)*cos(theta),xy[1]+(r+offs)*cos(phi)*sin(theta),z+(r+offs)*sin(phi))
        # Offset alternate latitudes for the faceted lozenge paneling.
        rows=[]
        for j in range(lat+1):
            phi=-pi*.5+(j+.0001)/(lat+.0002)*pi
            rows.append([xyz(phi,(i+(j%2)*.5)*T/n) for i in range(n)])
        a=B.verts([p for row in rows for p in row])
        for j in range(lat):
            for i in range(n):
                b=a+j*n+i;k=a+j*n+(i+1)%n;d=b+n;c=k+n
                # Ring LEDs lie over claret glass. Windows only on viewing decks.
                key='pink'+str((i//5+j//5)%4) if big else 'pale'
                it=(j%2==0)
                B.push((b,k,c if it else d),key)
                B.push((b if it else k,c,d),key if (i+j)%6 else ('pink2' if big else 'glass'))
        if not big:
            B.disk(z-r*.09,z+r*.07,r*1.005,r*1.005,'w1',n,xy)
            return
        # Ring-shaped viewing decks with short warm and cool interior windows inset between silver piers.
        for v in [-.32,.12]:
            phi=m.asin(v);rr=m.sqrt(1-v*v)*r+.5;zz=z+v*r
            B.disk(zz-.7,zz+1.15,rr,rr,'shadow',n,xy)
            B.disk(zz-.92,zz-.68,rr+.18,rr+.18,'rail',n,xy)
            B.disk(zz+1.08,zz+1.38,rr+.19,rr+.1,'led2',n,xy)
            for i in range(n):
                a1=(i+.06)*T/n;a2=(i+.83)*T/n
                B.poly([(xy[0]+(rr+.06)*cos(a1),xy[1]+(rr+.06)*sin(a1),zz-.51),(xy[0]+(rr+.06)*cos(a2),xy[1]+(rr+.06)*sin(a2),zz-.51),(xy[0]+(rr+.06)*cos(a2),xy[1]+(rr+.06)*sin(a2),zz+.91),(xy[0]+(rr+.06)*cos(a1),xy[1]+(rr+.06)*sin(a1),zz+.91)],'w3' if i%9==1 else 'w1' if i%6!=4 else 'w0')
        for j in range(2,lat-1):
            if j%2!=0:continue
            phi=-pi*.5+j/lat*pi
            if abs(sin(phi)+.32)<.09 or abs(sin(phi)-.12)<.10:continue
            h=.17/r
            B.shell([[xyz(phi+q,i*T/n,.10) for i in range(n)] for q in [-h,h]],'led'+str(j%4 if j%5 else 3),False,False)
        # Diagonal steel stitchwork reads at near-sphere camera, remains civil not neon sci-fi.
        for j in range(1,lat-1):
            for i in range(0,n,2):
                if abs(sin(-pi*.5+(j+.5)*pi/lat)+.30)<.08:continue
                B.pipe(rows[j][i],rows[j+1][(i+(j%2))%n],.18 if r>15 else .09,'rail',4)
    B.disk(.05,3.1,59,59,'cap',64);B.disk(3.1,5.1,59,54,'rail',64);B.disk(5.1,7.5,36,33,'concrete',64)
    angs=[m.radians(28)+T*j/3 for j in range(3)]
    for i,a in enumerate(angs):
        pos=lambda rad,h:(rad*cos(a),rad*sin(a),h)
        # Three flared raking columns with separate globes at each footing.
        B.pipe(pos(55,4),pos(8.3,91),4.73,'concrete',18,5.05)
        B.pipe(pos(8.2,5.6),pos(8.2,271),4.44,'concrete',20)
        B.pipe(pos(8.9,96),pos(8.9,266),1.18,'shadow',9)
        B.pipe(pos(7.5,275),pos(3.3,352),2.55,'concrete',12,1.82)
        sphere('foundation pearl',pos(44,0)[:2],24.8,9,24,12,False)
        # Isolated structural collars, NOT lit vertical tube in order to keep pearl contrast.
        for z in [126,154,187,217,239]:
            B.disk(z-.32,z+.32,4.61,4.61,'rail',20,pos(8.2,0)[:2])
    for z in [126,144,161.7,181.1,202]:
        sphere('space hotel',(0,0),z,6.3,26,14,False)
    sphere('lower sphere',(0,0),93,25,54,27,True)
    sphere('upper sphere',(0,0),268,22.5,56,26,True)
    sphere('space capsule',(0,0),351,8,38,16,True)
    for z in [111,238,248,286,344,359]:B.disk(z,z+.8,9 if z<280 else 5.4,9 if z<280 else 5.4,'rail',32)
    # Taper from the space capsule to the aerial with a triangulated lattice.
    def rr(z):return max(.23,3.55*(max(0.,1-(z-357)/110))**.7)
    lev=[357,364,372,380,387,394,401,408,414,419,424,429,434,439,444,449,454,459,464,467.5]
    for k in range(len(lev)-1):
        lo,hi=lev[k:k+2]
        for i in range(3):
            a=angs[i];a2=angs[(i+1)%3]; pp=lambda zz,aa:(rr(zz)*cos(aa),rr(zz)*sin(aa),zz)
            B.pipe(pp(lo,a),pp(hi,a),max(.12,rr(lo)*.095),'concrete',5)
            B.pipe(pp(lo,a),pp(hi,a2),max(.09,rr(lo)*.069),'rail',5)
            B.pipe(pp(hi,a),pp(hi,a2),max(.10,rr(lo)*.09),'rail',5)
    B.disk(467,468,.43,.15,'led0',8)
def build_towers(coords):
    collection=bpy.data.collections.new('LUJIAZUI | four surveyed landmarks');bpy.context.scene.collection.children.link(collection)
    out={}
    for st,fn,title in [('center',center,'Shanghai Tower • double-skin helix'),('swfc',swfc,'SWFC • aperture + observation bridge'),('jinmao',jinmao,'Jin Mao • pagoda and lantern'),('pearl',pearl,'Oriental Pearl • eleven spheres')]:
        b=Mesh(title,coords[st],collection,palette(st));fn(b);obj=b.finish();obj['assetFamily']='hero';obj['heroKey']=st;obj['nominalHeight']={'center':632.,'swfc':492.,'jinmao':420.5,'pearl':468.}[st];out[st]=obj
    return out

# Self-contained original hero-geometry test, not the finished city scene.
import os, sys, pathlib
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
build_towers({'center':(0,0),'swfc':(159,119),'jinmao':(5,194),'pearl':(-580,684)})
s.world=bpy.data.worlds.new('Twilight smoke-test world');s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.09,.14,.29,1);bg.inputs[1].default_value=.48
sun=bpy.data.lights.new('Late twilight','SUN');sun.energy=.9;sun.color=(.63,.74,1);sun.angle=.12
so=bpy.data.objects.new('Late twilight',sun);s.collection.objects.link(so);so.rotation_euler=(.48,-.67,-.6)
cam=bpy.data.cameras.new('FPV optical clearance');ob=bpy.data.objects.new('FPV optical clearance',cam);s.collection.objects.link(ob);s.camera=ob
cam.sensor_width=36;cam.lens=26;cam.clip_start=.4;cam.clip_end=22000
s.render.resolution_x=3840;s.render.resolution_y=2160;s.render.resolution_percentage=100
s.render.fps=60;s.view_settings.view_transform='AgX'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if '--build-only' in args:
 print('PORTAL_GEOMETRY_BUILT',len(bpy.data.objects),flush=True)
else:
 s.render.engine='CYCLES';c=bpy.context.preferences.addons['cycles'].preferences
 mode=os.environ.get('SH_SMOKE_DEVICE','CUDA');c.compute_device_type=mode;c.refresh_devices()
 found=[]
 for d in c.devices:
  d.use=(d.type==mode and 'A10' in d.name.upper())
  if d.use:found.append(d.name)
 if not found:raise RuntimeError('No NVIDIA A10 found; refusing CPU fallback')
 print('VERIFIED_DEVICE',found,flush=True)
 s.cycles.device='GPU';s.cycles.samples=12;s.cycles.use_denoising=True
 s.cycles.max_bounces=4;s.render.use_persistent_data=True
 root=pathlib.Path.cwd()/'portal-test';root.mkdir(exist_ok=True)
 for frame,pos in ((431,(184,94,474)),(439,(174,104,474))):
  s.frame_set(frame);ob.location=pos;ob.rotation_euler=(Vector((159,119,474))-ob.location).to_track_quat('-Z','Y').to_euler()
  s.render.filepath=str(root/f'portal-{frame:04d}.png')
  bpy.ops.render.render(write_still=True)
  assert pathlib.Path(s.render.filepath).stat().st_size>1024
  print('A10_FRAME_VERIFIED',frame,flush=True)
