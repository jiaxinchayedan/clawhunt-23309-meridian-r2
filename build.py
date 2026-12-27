"""MERIDIAN / editable counterbalanced reading light. Blender 5.3, no external assets.
Run in a fresh background process. Output is relative to the path of this script.
"""
import bpy as b, sys, argparse
from math import pi, sin, cos, radians as rad
from pathlib import Path
from mathutils import Vector
ap=argparse.ArgumentParser()
ap.add_argument('--out',default='built')
ap.add_argument('--render',default='')
ap.add_argument('--scale',type=int,default=100)
ap.add_argument('--samples',type=int,default=96)
arg=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
dest=Path(arg.out)
if not dest.is_absolute(): dest=Path(__file__).resolve().parent/dest
dest.mkdir(exist_ok=True,parents=True)
if (dest/'Meridian.blend').exists(): raise FileExistsError('Choose an unused --out directory')
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
S.name='MERIDIAN   /   Study light'
S.unit_settings.system='METRIC'
S.unit_settings.length_unit='MILLIMETERS'
D=b.data
def group(name):
    c=D.collections.new(name);S.collection.children.link(c);return c
C=group('00   /   Controls')
B=group('01   /   Plinth and dial')
M=group('02   /   Mast and crossbeam')
W=group('03   /   Flywheel and cord')
K=group('04   /   Counterweight')
A=group('05   /   Saddle and arm')
H=group('06   /   Optical head')
R=group('07   /   Studio')
V=group('08   /   Cameras')
def mm(t):return Vector(t)*.001
def place(c,n,data,pos,par=None,rot=(0,0,0)):
    o=D.objects.new(n,data);c.objects.link(o);o.parent=par;o.location=mm(pos);o.rotation_euler=rot
    if data is None:o.empty_display_type='PLAIN_AXES';o.empty_display_size=.012
    return o
ctrl=place(C,'MERIDIAN   |   Controls',None,(0,0,0))
ctrl.empty_display_type='CIRCLE';ctrl.empty_display_size=.155
params={'Drop_mm':(68.,0,194,'Travel of the lamp carriage in mm'),
        'Pitch_deg':(31.,-18,42,'Aim the shade up or down'),
        'Swing_deg':(-23.,-55,55,'Rotate the arm around the mast pivot'),
        'Light_pct':(72.,0,100,'Dim the optical insert and the pool of light'),
        'Fin_count':(9,4,13,'Number of radial cooling discs')}
for key,(value,lo,hi,desc) in params.items():
    ctrl[key]=value;ctrl.id_properties_ui(key).update(min=lo,max=hi,default=value,description=desc)
def bind(o,prop,idx,key,expr):
    fc=o.driver_add(prop,idx) if idx!=None else o.driver_add(prop)
    drv=fc.driver;drv.type='SCRIPTED'
    var=drv.variables.new();var.name='v';var.type='SINGLE_PROP'
    var.targets[0].id=ctrl;var.targets[0].data_path='["'+key+'"]';drv.expression=expr
def surf(n,rgb,metal,rough,coat=0,grain=None):
    m=D.materials.new(n);m.diffuse_color=(*rgb,1)
    tree=m.node_tree;bs=tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',.16)]:
        bs.inputs[k].default_value=v
    if grain:
        freq,bump,diff=grain
        def node(t,x,y):
            nd=tree.nodes.new(t);nd.location=(x,y);return nd
        p=node('ShaderNodeTexCoord',-1100,100)
        noise=node('ShaderNodeTexNoise',-860,100)
        noise.inputs['Scale'].default_value=freq;noise.inputs['Detail'].default_value=3.0
        tree.links.new(p.outputs['Object'],noise.inputs[0])
        rng=node('ShaderNodeMapRange',-565,140)
        rng.inputs[3].default_value=rough-diff;rng.inputs[4].default_value=rough+diff
        tree.links.new(noise.outputs['Fac'],rng.inputs[0]);tree.links.new(rng.outputs[0],bs.inputs['Roughness'])
        bu=node('ShaderNodeBump',-530,-155)
        bu.inputs['Strength'].default_value=.22;bu.inputs['Distance'].default_value=bump*.001
        tree.links.new(noise.outputs['Fac'],bu.inputs['Height']);tree.links.new(bu.outputs[0],bs.inputs['Normal'])
    return m
wine=surf('01 / Oxblood enamel',(.194,.009,.012),.15,.272,.4,(1560,.051,.146))
ox=surf('02 / Cordovan enamel',(.096,.009,.008),.17,.345,.285,(1470,.046,.13))
gold=surf('03 / Satin brass',(.62,.325,.118),.965,.332,.075,(3100,.021,.155))
pale=surf('04 / Turned champagne',(.85,.61,.32),.925,.258,.046,(3800,.016,.114))
bronze=surf('05 / Antique bronze',(.28,.122,.036),.87,.317,.14,(2100,.017,.085))
nickel=surf('06 / Polished nickel',(.52,.55,.53),.94,.195,.08,(3800,.007,.067))
dark=surf('07 / Black chrome',(.045,.053,.052),.76,.29,.1,(2400,.016,.07))
matte=surf('08 / Carbon',(.012,.015,.014),.04,.54,0,(1300,.047,.10))
linen=surf('09 / Woven sand',(.303,.133,.038),.1,.62,0,(2400,.15,.14))
# Spun cord. Bias-cut diagonal ribs are generated in object space.
nt=linen.node_tree; bs=nt.nodes.get('Principled BSDF')
wc=nt.nodes.new('ShaderNodeVectorRotate');wc.location=(-820,-375);wc.rotation_type='Y_AXIS';wc.inputs['Angle'].default_value=.55
nt.links.new(nt.nodes.get('Texture Coordinate').outputs['Object'],wc.inputs['Vector'])
wv=nt.nodes.new('ShaderNodeTexWave');wv.location=(-600,-410);wv.bands_direction='Z';wv.inputs['Scale'].default_value=325
nt.links.new(wc.outputs[0],wv.inputs['Vector'])
cr=nt.nodes.new('ShaderNodeValToRGB');cr.location=(-260,-490)
cr.color_ramp.elements[0].color=(.077,.042,.018,1);cr.color_ramp.elements[1].color=(.23,.12,.044,1)
nt.links.new(wv.outputs['Fac'],cr.inputs[0]);nt.links.new(cr.outputs[0],bs.inputs['Base Color'])
bu=nt.nodes.new('ShaderNodeBump');bu.location=(10,-505)
bu.inputs['Strength'].default_value=.37;bu.inputs['Distance'].default_value=.00029
nt.links.new(wv.outputs['Fac'],bu.inputs['Height']);nt.links.new(nt.nodes.get('Bump').outputs[0],bu.inputs['Normal']);nt.links.new(bu.outputs[0],bs.inputs['Normal'])
cream=surf('10 / Warm reflector',(.815,.758,.63),.09,.27,.24)
lens=surf('11 / Opal diffuser',(.97,.934,.81),.03,.36,.19,(3600,.035,.04))
p=lens.node_tree.nodes.get('Principled BSDF')
p.inputs['Emission Color'].default_value=(1,.652,.344,1)
bind(p.inputs['Emission Strength'],'default_value',None,'Light_pct','v*0.132')
stage=surf('12 / Mineral teal sweep',(.037,.065,.068),.04,.68,0,(860,.10,.084))
line=surf('13 / Index inlay',(.98,.66,.19),.32,.3)
Y=(-pi/2,0,0);X=(0,pi/2,0)
def bevel(o,r):
    if not r:return
    v=o.modifiers.new('Soft machined edges','BEVEL');v.width=r*.001;v.segments=4;v.limit_method='ANGLE';v.harden_normals=True
    wn=o.modifiers.new('Face weighting','WEIGHTED_NORMAL');wn.keep_sharp=True
def mesh(c,n,pos,verts,faces,mat,par=None,rot=(0,0,0),edge=0,smooth=True):
    d=D.meshes.new(n);d.from_pydata([mm(a) for a in verts],[],faces);d.update()
    if mat:d.materials.append(mat)
    o=place(c,n,d,pos,par,rot)
    if smooth:
        for f in d.polygons:f.use_smooth=True
    bevel(o,edge)
    return o
def turn(c,n,pos,profile,mat,par=None,rot=(0,0,0),edge=0,N=112,closed=False):
    # Closed profiles wind from the underside out and then up the outer wall.
    vv=[];ff=[];rings=[]
    for r,z in profile:
        if r==0:rings.append([len(vv)]*N);vv.append((0,0,z))
        else:
            rings.append(list(range(len(vv),len(vv)+N)))
            vv.extend((r*cos(i*2*pi/N),r*sin(i*2*pi/N),z) for i in range(N))
    for a,l in zip(rings,rings[1:]+(rings[:1] if closed else [])):
        for i in range(N):
            j=(i+1)%N;ff.append(tuple(dict.fromkeys([a[i],a[j],l[j],l[i]])))
    obj=mesh(c,n,pos,vv,ff,mat,par,rot,edge)
    for i,f in enumerate(obj.data.polygons):
        q=i//N; f.use_smooth=abs(profile[q][1]-profile[(q+1)%len(profile)][1])>.00001
    return obj
def cyl(c,n,pos,r,h,mat,par=None,rot=(0,0,0),edge=.35,N=88):
    return turn(c,n,pos,[(0,-h/2),(r,-h/2),(r,h/2),(0,h/2)],mat,par,rot,min(h/3,r*.45,edge),N)
def ring(c,n,pos,r,t,mat,par=None,rot=(0,0,0),N=112):
    return turn(c,n,pos,[(r+t*cos(i*pi/8),t*sin(i*pi/8)) for i in range(16)],mat,par,rot,0,N,True)
def block(c,n,pos,size,mat,par=None,rot=(0,0,0),edge=1.1):
    x,y,z=[v/2 for v in size]
    verts=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    return mesh(c,n,pos,verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,par,rot,edge,False)
def bar(c,n,a,z,r,mat,par=None):
    d=Vector(z)-Vector(a);mid=(Vector(z)+Vector(a))/2
    return cyl(c,n,mid,r,d.length,mat,par,d.to_track_quat('Z','Y').to_euler(),min(r*.3,.65),48)
def strand(c,n,pts,r,mat,par=None,curved=False):
    d=D.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=r*.001;d.bevel_resolution=5;d.use_fill_caps=True;d.resolution_u=16
    sp=d.splines.new('BEZIER' if curved else 'POLY')
    if curved:
        sp.bezier_points.add(len(pts)-1)
        for v,co in zip(sp.bezier_points,pts):
            v.co=mm(co);v.handle_left_type=v.handle_right_type='AUTO'
    else:
        sp.points.add(len(pts)-1)
        for v,co in zip(sp.points,pts):v.co=(*mm(co),1)
    d.materials.append(mat)
    return place(c,n,d,(0,0,0),par)
def bolt(c,pos,par=None,r=4):
    x,y,z=pos
    cyl(c,'Screw / bezel',pos,r,2,pale,par,Y,.4,48)
    ring(c,'Screw / seat',(x,y-.2,z),r+.05,.39,bronze,par,Y,64)
    block(c,'Screw / slot',(x,y-1,z),(r*1.32,.14,.72),dark,par,(0,rad((x+y*2+z*1.1)%145-62),0),.06)
# Heavy recessed base, rotary control and a fabric supply lead.
base=place(B,'Plinth',None,(31,0,0))
for z,r,h,mat,name in [(2.6,126,5.2,matte,'Cork sole'),(6,133,3.2,bronze,'Foot band'),(8.2,134,2.4,pale,'Plinth piping')]:
    cyl(B,name,(0,0,z),r,h,mat,base,edge=.85,N=160)
turn(B,'Cast plinth',(0,0,0),[(0,9),(133,9),(135,10),(135.5,12),(135.4,16),(134.9,19),(133,21.5),(130,23),(122,25.7),(112,27.6),(106,28),(0,28)],wine,base,N=192)
ring(B,'Perimeter bead',(0,0,27.8),106,1.05,gold,base,N=160)
cyl(B,'Recessed plateau',(0,0,28.1),103,1.3,ox,base,edge=.5,N=144)
cyl(B,'Control island',(0,0,28.8),100,.95,wine,base,edge=.37,N=144)
for x,y in [(-75,-39),(-75,39),(60,61)]:
    cyl(B,'Captive stud',(x,y,29.6),3.7,1.5,bronze,base,edge=.45,N=48)
    cyl(B,'Hex drive',(x,y,30.38),1.84,.16,dark,base,edge=.05,N=6)
dial=place(B,'Dimmer mounting',None,(74,-50,29))
cyl(B,'Dimmer / gasket',(0,0,1),28,2,matte,dial)
cyl(B,'Dimmer / scale',(0,0,2.25),27,1.6,dark,dial)
ring(B,'Dimmer / bezel',(0,0,2.6),27,.78,pale,dial)
for i in range(31):
    phi=rad(225-9*i);major=i%5==0
    block(B,'Dial graduation',(23.4*cos(phi),23.4*sin(phi),3.16),(4.1 if major else 2,.98 if major else .54,.23),pale,dial,(0,0,phi),.09)
knob=place(B,'Dimming spindle',None,(0,0,3),dial)
bind(knob,'rotation_euler',2,'Light_pct','3.926990817-v*0.0471238898')
turn(B,'Grip / lathed',(0,0,0),[(0,0),(17,0),(18,1),(18,4),(17.6,4.4),(17.6,16),(16.8,17.4),(15.5,18),(0,18)],gold,knob,edge=.32)
for i in range(64):
    t=i*pi/32
    cyl(B,'Knurl',(17.58*cos(t),17.58*sin(t),10.15),.49,11.3,pale,knob,edge=.16,N=10)
cyl(B,'Dimmer crown',(0,0,18.2),15.5,1,dark,knob,edge=.32)
block(B,'Pointer',(10.5,0,18.78),(8,1.62,.25),line,knob,edge=.11)
cyl(B,'Power ferrule',(-82,64,14),6,35,dark,rot=(0,pi/2,-.5))
strand(B,'Supply / textile',[(-94,70,14),(-153,88,3.61),(-265,56,3.61),(-390,93,3.61),(-515,205,3.61),(-1010,225,3.61)],3.6,matte,curved=True)
for idx,v in enumerate(D.curves['Supply / textile'].splines[0].bezier_points):
    v.handle_left_type=v.handle_right_type='FREE'
    dv=mm([(-16,8,0),(-26,0,0),(-45,0,0),(-48,32,0),(-69,22,0),(-66,0,0)][idx])
    v.handle_left=v.co-dv;v.handle_right=v.co+dv
for i in range(4):
    cyl(B,'Cable / strain relief',(-97-i*2.85,72+i*1.35,14-.26*i),5.43-.25*i,2,matte,rot=(0,pi/2,-.47),edge=.48,N=40)
# A steel spine supports a raised yoke behind the grooved wheel.
for z,r,h,mat in [(32,35,6,dark),(36,33,4,pale),(44,27,14,wine),(52,24,4,bronze),(55,21,3,pale)]:
    cyl(M,'Mast socket',(0,29,z),r,h,mat,edge=1)
block(M,'Mast / box section',(0,29,259),(32,29,411),wine,edge=5.8)
for i in [-1,1]:
    block(M,'Mast / edge fillet',(i*13.2,19,260),(2.1,3,405),gold,edge=.9)
block(M,'Inset / vertical rule',(0,14.1,260),(13,1.5,401),ox,edge=.63)
for i in range(39):
    block(M,'Mast / gauge tick',(-1.4,13.25,70+i*10),(8 if i%5==0 else 4,.38,.72),pale,edge=.12)
block(M,'Crossbeam',(0,31,465),(175,29,22),wine,edge=5)
block(M,'Crossbeam / brass rail',(0,16.2,465),(160,1.6,4),gold,edge=.65)
for sign in (-1,1):
    cyl(M,'Endcap',(sign*86,31,465),10,5,gold,rot=X,edge=.82)
    bolt(M,(sign*77,15,465))
block(M,'Wheel / rear cheek',(0,31,505),(36,19,80),ox,edge=6)
cyl(M,'Wheel / pillow block',(0,31,538),19,22,wine,rot=Y,edge=1.8)
cyl(M,'Axle / bearing',(0,17,538),15,13,bronze,rot=Y,edge=1)
cyl(M,'Axle pin',(0,3,538),6.7,46,nickel,rot=Y,edge=.58)
for z in (39,457):
    block(M,'Rail bracket',(29,15,z),(24,51,16),wine,edge=3.6)
    cyl(M,'Rail bushing',(29,0,z),10,19,gold,edge=1)
    bolt(M,(29,-10,z))
cyl(M,'Carriage guide',(29,0,248),7,414,nickel,edge=1)

# Single sheave: pitch radius 63 mm. The cord bears directly on the inner channel.
wh=place(W,'Sheave axis',None,(0,0,538))
bind(wh,'rotation_euler',1,'Drop_mm','v/63')
turn(W,'Wheel / turned rim',(0,0,0),[(52,-7),(65,-7),(65.7,-6),(65.7,-4.2),(62,-2.25),(60.8,-1),(60.8,1),(62,2.25),(65.7,4.2),(65.7,6),(65,7),(52,7)],gold,wh,Y,.47,160,True)
for s in [-1,1]:
    ring(W,'Wheel / lip',(0,s*6.97,0),62.8, .72,pale,wh,Y)
    ring(W,'Wheel / patina',(0,s*7,0),56,.81,bronze,wh,Y)
for i in range(8):
    phi=i*pi/4
    block(W,'Wheel / spoke',(34*cos(phi),0,34*sin(phi)),(43,8,7),gold,wh,(0,-phi,0),2.4)
    cyl(W,'Wheel / pin',(56*cos(phi),-7,56*sin(phi)),1.97,1.4,pale,wh,Y,.37,40)
cyl(W,'Wheel / boss',(0,0,0),16,20,bronze,wh,Y,1)
cyl(W,'Wheel / bearing',(0,-11,0),13,4,gold,wh,Y,.83)
ring(W,'Wheel / hub trim',(0,-13,0),11,.65,pale,wh,Y)
cyl(W,'Hub / nut',(0,-16,538),8.6,6.7,dark,rot=Y,edge=.47,N=6)
bolt(W,(0,-20,538),r=5.6)
cyl(W,'Wheel / witness dot',(0,-7.36,59.5),2.42,1.23,wine,wh,Y,.43,40)
carrier=place(A,'Carriage',None,(29,0,394))
weight=place(K,'Balance',None,(-63,0,151))
bind(carrier,'location',2,'Drop_mm','(394-v)*0.001')
bind(weight,'location',2,'Drop_mm','(151+v)*0.001')
pts=[(-63,0,151+78)]+[(63*cos(pi-i*pi/128),0,538+63*sin(pi-i*pi/128)) for i in range(129)]+[(63,0,394+33)]
cord=strand(W,'Suspension / continuous',pts,2.22,linen)
sp=cord.data.splines[0]
bind(sp.points[0],'co',2,'Drop_mm','(229+v)*0.001')
bind(sp.points[-1],'co',2,'Drop_mm','(427-v)*0.001')
# Lathe-turned counterweight and end-fittings.
turn(K,'Pendulum / shell',(0,0,0),[(0,-58),(12,-58),(17,-56),(21,-52),(22,-46),(22,46),(21,52),(17,56),(12,58),(0,58)],wine,weight,edge=1)
for d in (-1,1):
    cyl(K,'Weight / ferrule',(0,0,d*44),22.6,10,gold,weight,edge=1)
    for m in (36,41,47):ring(K,'Weight / pinstripe',(0,0,d*m),22 if m==36 else 22.5,.47,pale,weight)
    cyl(K,'Weight / cap',(0,0,d*58),12,5.5,bronze,weight,edge=.87)
cyl(K,'Cord / compression cap',(0,0,67),8.8,15,gold,weight,edge=1)
cyl(K,'Cord / end bush',(0,0,76),5,7,dark,weight,edge=.68)
for j in range(3):ring(K,'Cord / collar',(0,0,64+3*j),8.7,.51,pale,weight)
# Right carriage with bearing bores and a slim two-stage rotating boom.
def sleeve(c,n,pos,ri,ro,h,mat,par):
    return turn(c,n,pos,[(ri,-h/2),(ro,-h/2),(ro,h/2),(ri,h/2)],mat,par,edge=.58,N=88,closed=True)
sleeve(A,'Carriage / tubular housing',(0,0,0),7.24,14.5,68,ox,carrier)
for d in (-1,1):
    sleeve(A,'Carriage / slide bearing',(0,0,d*30),7.1,15.3,11,gold,carrier)
    ring(A,'Bearing lip',(0,0,d*35),14,.75,pale,carrier)
block(A,'Saddle / transfer link',(36,0,0),(52,22,25),wine,carrier,edge=4)
for u in (21,44):bolt(A,(u,-11,0),carrier,3.6)
block(A,'Gauge / travelling pointer',(-18,7,0),(28,5,4),gold,carrier,edge=.89)
block(A,'Gauge / vermilion',(-28,7,0),(8,6,4.1),wine,carrier,edge=.77)
cyl(A,'Cord / fixing',(34,0,19),8,15,gold,carrier,edge=1)
cyl(A,'Cord / grommet',(34,0,29),5,10,dark,carrier,edge=.6)
cyl(A,'Swivel / seat',(66,0,0),15,51,bronze,carrier,edge=1)
swing=place(A,'Azimuth',None,(66,0,0),carrier)
bind(swing,'rotation_euler',2,'Swing_deg','v*0.0174532925199433')
cyl(A,'Swivel / journal',(0,0,0),18,41,wine,swing,edge=2)
for d in (-1,1):
    cyl(A,'Swivel / thrust plate',(0,0,d*23),17,5,pale,swing,edge=.7)
    ring(A,'Swivel / gasket',(0,0,d*20),17,.71,dark,swing)
cyl(A,'Pivot / adjuster',(0,0,27),9,5,gold,swing,edge=.65,N=8)
for i in (-1,1):
    cyl(A,'Beam / hollow boom',(71,0,12*i),5.3,119,gold,swing,X,.65)
    for x in [21,119]:
        cyl(A,'Beam / coupling',(x,0,12*i),7.2,14,dark,swing,X,.75)
        ring(A,'Beam / accent',(x,0,12*i),7,.65,pale,swing,X)
cyl(A,'Beam / power conduit',(70,0,0),3.86,119,ox,swing,X,.6)
block(A,'Trunnion / bridge',(132,0,0),(20,46,37),wine,swing,edge=5.7)
# Fork straddles shade. Clear sector below the pivots, independent of azimuth.
for i in (-1,1):
    bar(A,'Yoke / angled arm',(132,14*i,0),(176,78*i,0),7.25,gold,swing)
    cyl(A,'Yoke / rail',(213,78*i,0),7.25,75,gold,swing,X,.92)
    cyl(A,'Yoke / elbow',(176,78*i,0),9,15,wine,swing,edge=2.4)
    cyl(A,'Yoke / cap',(176,78*i,7.4),5.5,2.2,pale,swing,edge=.42)
    cyl(A,'Yoke / pivot',(252,78*i,0),15,19,wine,swing,Y,1.6)
    cyl(A,'Yoke / bearing',(252,63*i,0),10,15,bronze,swing,Y,1.3)
    cyl(A,'Yoke / end plate',(252,88*i,0),12,3,gold,swing,Y,.9)
    cyl(A,'Yoke / nut',(252,91*i,0),7.3,4,pale,swing,Y,.42,8)
bolt(A,(252,-93.4,0),swing)
head=place(H,'Elevation',None,(252,0,0),swing)
bind(head,'rotation_euler',1,'Pitch_deg','-v*0.0174532925199433')
cyl(H,'Head / spindle',(0,0,0),7,151,nickel,head,Y,.7)
for i in (-1,1):
    cyl(H,'Head / cup',(0,i*54,0),14.2,9,gold,head,Y,1.3)
    ring(H,'Head / index',(0,i*58.4,0),12.4,.62,pale,head,Y)
# Enamel bell shell from a revolved profile with a continuous return edge.
shell=[(96,-61),(96.4,-59),(96,-57.5),(93.2,-56.2),(90,-55),(86,-53),
       (77,-47),(68,-39),(61.5,-31),(57,-22),(54.5,-13),(53,0),(51,9),
       (48,16),(42,21),(34,24.5),(26,26),(16,26),(16,23),(26,23),
       (34,21),(41,18),(45,14),(48,8),(50,-1),(51,-13),(54,-23),
       (59,-33),(66,-41),(75,-49),(84,-55),(90,-58),(93,-61)]
bell=turn(H,'Canopy / enamel hood',(0,0,0),shell,wine,head,edge=.48,N=192,closed=True)
bell.data.materials.append(cream)
for p in bell.data.polygons:
    if p.index//192>=18:p.material_index=1
ring(H,'Canopy / rolled hem',(0,0,-60.5),95.45,2.1,pale,head,N=192)
ring(H,'Canopy / lower pinstripe',(0,0,-52.9),85.9,.66,gold,head,N=192)
ring(H,'Canopy / reveal',(0,0,11),50.3,.87,gold,head)
cyl(H,'Optics / carrier',(0,0,-6),16,58,dark,head,edge=1.2)
cyl(H,'Optics / lock ring',(0,0,-27.9),23,4,cream,head,edge=.58)
cyl(H,'Optics / reflector core',(0,0,-33),44,8,cream,head,edge=2)
turn(H,'Optics / opal dish',(0,0,0),[(0,-51),(22,-50.6),(33,-49),(40,-46),(43,-43),(44,-39),(44,-36),(0,-36)],lens,head,edge=.4,N=128)
ring(H,'Optics / seal',(0,0,-37),44,1.2,gold,head)
cyl(H,'Head / base collar',(0,0,26),32,6,bronze,head,edge=1)
cyl(H,'Head / heat spreader',(0,0,47),16.4,38,dark,head,edge=.6)
fin=sleeve(H,'Heatsink / discs',(0,0,31),16.35,30,1.86,gold,head)
arr=fin.modifiers.new('Cooling stack / adjustable','ARRAY');arr.use_relative_offset=False;arr.use_constant_offset=True
arr.constant_offset_displace=(0,0,.0036)
bind(arr,'count',None,'Fin_count','v')
bind(arr,'constant_offset_displace',2,'Fin_count','0.032/(v-1)')
cyl(H,'Head / cap',(0,0,66.5),22,5.5,wine,head,edge=1.5)
ring(H,'Head / coin edge',(0,0,68),20,.81,gold,head)
cyl(H,'Head / screw',(0,0,70),9,3,gold,head,edge=.86,N=8)
block(H,'Head / drive slot',(0,0,71.56),(10,1.6,.17),dark,head,edge=.07)
# The cutting tool leaves concentric lines on the wide faces of the wheel.
spun=gold.copy();spun.name='19 / Face-turned brass'
D.objects['Wheel / turned rim'].data.materials[0]=spun
stree=spun.node_tree;nodes=stree.nodes
spiral=nodes.new('ShaderNodeTexWave');spiral.location=(-985,-440)
spiral.wave_type='RINGS';spiral.rings_direction='Z';spiral.inputs['Scale'].default_value=652
spiral.inputs['Distortion'].default_value=1.2;spiral.inputs['Detail Scale'].default_value=.67
stree.links.new(nodes.get('Texture Coordinate').outputs['Object'],spiral.inputs[0])
mark=nodes.new('ShaderNodeBump');mark.location=(-234,-325)
mark.inputs['Strength'].default_value=.23;mark.inputs['Distance'].default_value=.000037
stree.links.new(spiral.outputs[0],mark.inputs['Height']);stree.links.new(nodes['Bump'].outputs[0],mark.inputs['Normal'])
stree.links.new(mark.outputs[0],nodes['Principled BSDF'].inputs['Normal'])
# Supply layout. The internal runs indicate reserved wireways in solid product shells.
E=group('09   /   Power path   |   DC pair')
cablemat=surf('14 / Graphite flex',(.021,.023,.02),.07,.385,.14,(5700,.031,.113))
rubber=surf('15 / Moulded strain boot',(.009,.009,.008),.0,.48,0,(2950,.021,.11))
ins=surf('16 / Amber loom tracer',(.81,.143,.023),.18,.37,.11)
pcb=surf('17 / Driver case',(.033,.088,.066),.26,.34)
def wire(n,pts,par=None,r=1.75):
    return strand(E,n,pts,r,ins,par)
wire('01 / Mains in',[(-94,70,14),(-51,48,14),(-8,8,17)],r=2.65)
block(E,'02 / LED supply and dimmer',(28,8,17),(74,39,14.5),pcb,edge=2)
for i in (-1,1):
    block(E,'Module / end clamp',(28+i*33,8,17),(6,40,15.1),dark,edge=.9)
wire('02a / Dimmer control',[(56,-9,17),(74,-28,17),(74,-50,17),(74,-50,32)],r=1.35)
wire('03 / Riser pair',[(0,23,17),(0,30,26),(0,30,387),(8,30,401),(43,30,401),(43,30,379)])
# The stationary socket projects to the rear of the suspension plane.
block(M,'Power / riser collar',(18,31,401),(10,23,25),ox,edge=3.5)
cyl(M,'Power / outlet shank',(30,30,401),6.4,24,gold,rot=X,edge=1.1)
for x in [24,33]:
    cyl(M,'Outlet / flange',(x,30,401),8.75,5.2,bronze,rot=X,edge=.7)
    ring(M,'Outlet / bead',(x,30,401),8.57,.48,pale,rot=X,N=64)
cyl(M,'Power / elbow',(43,30,401),10,19,wine,edge=2)
cyl(M,'Socket / service plug',(43,30,410.8),6,2.1,gold,edge=.55,N=8)
block(M,'Socket / service slot',(43,30,411.9),(7,1.1,.13),dark,rot=(0,0,rad(24)),edge=.06)
def boot(n,x,y,z,par=None):
    pos=(x,y,z)
    cyl(E,n+' / gland',(x,y,z+11),7.4,6.7,gold,par,edge=.74,N=8)
    cyl(E,n+' / seal',(x,y,z+8.1),5.8,2.6,bronze,par,edge=.45)
    turn(E,n+' / boot',pos,[(0,-3),(3.53,-3),(4,-2.5),(5,6),(5.4,7.8),(0,7.8)],rubber,par,edge=.25,N=64)
    for j in range(4):
        ring(E,n+' / rib',(x,y,z-1+j*2.16),4.05+.26*j,.56,rubber,par,N=48)
    ring(E,n+' / brass telltale',(x,y,z+6.25),5.05,.41,pale,par,N=48)
boot('Fixed',43,30,379)
boot('Moving',66,0,-38,carrier)
# Both legs share a travelling semicircle. Equal and opposite length changes.
# Control points at each end of the return have exactly vertical tangents.
dx,dy=52,-30
looppts=[(43,30,379)]
for j in range(65):
    t=pi*j/64
    looppts.append((43+dx*(1-cos(t))/2,30+dy*(1-cos(t))/2,220-(dx*dx+dy*dy)**.5/2*sin(t)))
looppts.append((95,0,356))
loop=strand(E,'04 / U return',looppts,2.81,cablemat)
ps=loop.data.splines[0].points
for k in range(1,66):
    bind(ps[k],'co',2,'Drop_mm',str(round(looppts[k][2],9))+'*0.001-v*0.0005')
bind(ps[-1],'co',2,'Drop_mm','(356-v)*0.001')
wire('05 / Stationary core',[(66,0,-38),(66,0,0)],carrier)
wire('06 / Arm pair',[(0,0,0),(132,0,0),(132,-14,0),(176,-78,0),(252,-78,0),(252,-64,0)],swing)
wire('07 / Head feed',[(0,-64,0),(0,0,0),(0,0,-34)],head)
for n,pa,origin,axis in [('Swivel',carrier,(66,0,0),(0,0,0)),('Tilt',swing,(252,-64,0),Y)]:
    cyl(E,n+' / rotary insulator',origin,4.5,11,rubber,pa,axis,.4,48)
    for side in [-1,1]:
        pt=Vector(origin)+(Vector((0,side*2.6,0)) if axis==Y else Vector((0,0,side*2.6)))
        cyl(E,n+' / rotary contact',pt,4.8,3,gold,pa,axis,.33,48)
cyl(E,'08 / LED board',(0,0,-34),36,1.6,pcb,head,edge=.46)
for j in range(12):
    phi=j*pi/6
    block(E,'LED / package',(27*cos(phi),27*sin(phi),-35.34),(4.1,3.2,1.2),cream,head,(0,0,phi),.26)
# Clamps and witness marks on the real interfaces.
for i in [-1,1]:
    ring(A,'Conduit / ferrule',(70+i*41,0,0),3.98,.46,bronze,swing,X,N=56)
    ring(A,'Swivel / reveal',(0,0,i*17.65),17.98,.44,bronze,swing,N=80)
    ring(A,'Pivot / washer',(252,i*87.8,0),13.4,.68,pale,swing,Y,N=80)
    for j in range(3):
        t=(j*120+30)*pi/180
        cyl(A,'Plate / countersink',(252+9.6*cos(t),i*89.52,9.6*sin(t)),1.27,.28,dark,swing,Y,.09,24)
    for s in [-1,1]:
        ring(K,'Weight / recess',(0,0,i*(44+s*5.5)),21.74,.43,bronze,weight)
for j in range(16):
    phi=j*pi/8
    cyl(H,'Heat spreader / vent',(18*cos(phi),18*sin(phi),69.23),1.15,.25,dark,head,edge=.09,N=16)
for z in (49.8,55.1):
    ring(M,'Base / assembly joint',(0,29,z),26.9 if z<50 else 21,.48,dark)

def soft(n,pos,target,w,color,size,par=None):
    data=D.lights.new(n,'AREA');data.energy=w;data.color=color;data.shape='DISK';data.size=size*.001
    o=place(R if par==None else H,n,data,pos,par)
    o.rotation_euler=(mm(target)-mm(pos)).to_track_quat('-Z','Y').to_euler()
    return o
beam=soft('Light / reading pool',(0,0,-53),(0,0,-550),4,(1,.664,.351),81,head)
beam.data.spread=rad(109)
bind(beam.data,'energy',None,'Light_pct','v*0.086')

# Stretched pores, growth bands, and finer interrupted streaks share local metric scale.
def texture(m):
    t=m.node_tree
    def node(typ,x,y):
        a=t.nodes.new('ShaderNode'+typ);a.location=(x,y);return a
    def connect(a,out,z,i):t.links.new(a.outputs[out],z.inputs[i])
    return node,connect,t.nodes['Principled BSDF']
def ramp(n,pts):
    r=n.color_ramp
    for i,(p,c) in enumerate(pts):
        k=r.elements[i] if i<=1 else r.elements.new(p)
        k.position=p;k.color=(*c,1)
def grain(m,scale,stretch,detail,lower,upper,amount): 
    N,L,Bs=texture(m)
    tex=N('TexCoord',-1510,740);mult=N('VectorMath',-1310,740);mult.operation='MULTIPLY'
    mult.inputs[1].default_value=stretch;L(tex,'Object',mult,0)
    a=N('TexNoise',-1090,740);a.inputs['Scale'].default_value=scale;a.inputs['Detail'].default_value=detail
    a.inputs['Roughness'].default_value=.625;L(mult,0,a,0)
    r=N('ValToRGB',-790,740);ramp(r,[(.235,lower),(.765,upper)]);L(a,0,r,0);L(r,0,Bs,'Base Color')
    b=N('Bump',-330,760);b.inputs['Distance'].default_value=amount*.001;b.inputs['Strength'].default_value=.29
    L(a,0,b,'Height')
    if m.node_tree.nodes.get('Bump')!=b:L(m.node_tree.nodes['Bump'],0,b,'Normal')
    L(b,0,Bs,'Normal')
    if m in (wine,ox):
        L(b,0,Bs,'Coat Normal');Bs.inputs['Coat Roughness'].default_value=.176
    if m in (pale,gold,bronze,nickel,spun):
        Bs.inputs['Anisotropic'].default_value=.255
    return a
for m,lo,hi in [(wine,(.092,.0038,.0038),(.143,.0075,.006)),(ox,(.041,.0028,.0025),(.082,.005,.004))]:
    grain(m,561,(1,1,1),4,lo,hi,.024)
grain(spun,138,(1.2,1.2,4),3,(.25,.125,.034),(.51,.278,.089),.011)
stree.links.new(mark.outputs[0],nodes['Bump.002'].inputs['Normal'])
grain(gold,100,(1.7,1.7,23),3,(.275,.134,.041),(.55,.295,.098),.019)
grain(pale,138,(1,1,30),3,(.44,.255,.091),(.835,.563,.252),.015)
grain(bronze,95,(1,1,18),3,(.142,.06,.023),(.32,.143,.036),.018)
grain(nickel,250,(13,13,1),2.2,(.24,.246,.22),(.53,.532,.491),.011)
walnut=surf('18 / Oiled American walnut',(.11,.055,.024),0,.54,.107,(1200,.043,.135))
n=grain(walnut,5.7,(.88,8.5,2),5,(.016,.006,.0025),(.099,.045,.016),.19)
n.inputs['Distortion'].default_value=1.95
N,L,Bs=texture(walnut)
Bs.inputs['Coat Roughness'].default_value=.35
st=N('VectorMath',-1280,1300);st.operation='MULTIPLY';st.inputs[1].default_value=(.8,42,1)
L(walnut.node_tree.nodes.get('Texture Coordinate'),'Object',st,0)
vein=N('TexNoise',-1000,1300);vein.inputs['Scale'].default_value=12;vein.inputs['Distortion'].default_value=.66
vein.inputs['Detail'].default_value=3;L(st,0,vein,0)
r=N('ValToRGB',-640,1300);ramp(r,[(.25,(.24,.195,.145)),(.58,(1,.95,.89)),(.79,(1,.99,.95))]);L(vein,0,r,0)
g=N('MixRGB',-295,1050);g.blend_type='MULTIPLY';g.inputs[0].default_value=.76
L(walnut.node_tree.nodes['Color Ramp'],0,g,1);L(r,0,g,2);L(g,0,Bs,'Base Color')
b2=N('Bump',-100,790);b2.inputs['Distance'].default_value=.000073;b2.inputs['Strength'].default_value=.37
L(vein,0,b2,'Height');L(walnut.node_tree.nodes['Bump.001'],0,b2,'Normal');L(b2,0,Bs,'Normal')
# Broad quarter-sawn figure and finer streaks intersect with a low-contrast hue shift.
q=N('VectorMath',-1350,1890);q.operation='MULTIPLY';q.inputs[1].default_value=(1.4,11,4)
L(walnut.node_tree.nodes.get('Texture Coordinate'),'Object',q,0)
w=N('TexWave',-1040,1890);w.wave_type='RINGS';w.rings_direction='Z'
w.inputs['Scale'].default_value=1.9;w.inputs['Distortion'].default_value=8.2
w.inputs['Detail'].default_value=5;w.inputs['Detail Scale'].default_value=.53
L(q,0,w,0)
f=N('ValToRGB',-702,1830);ramp(f,[(0,(.41,.31,.19)),(.54,(.9,.87,.86)),(1,(1,.99,.98))]);L(w,0,f,0)
j=N('MixRGB',-300,1660);j.blend_type='MULTIPLY';j.inputs[0].default_value=.37
L(g,0,j,1);L(f,0,j,2);L(j,0,Bs,'Base Color')
desk=block(R,'Studio / walnut worktop',(0,-309,-20),(5900,2230,40),walnut,edge=4.1)
desk.hide_select=True
plaster=grain(stage,1.3,(1,1,1),7,(.032,.057,.058),(.058,.091,.085),.64)
wall=block(R,'Studio / plaster',(0,1040,1120),(6400,55,3800),stage,edge=1)
wall.hide_select=True
# Broad, slightly out-of-focus window shade. Keep architectural detail behind the product.
world=D.worlds.new('Window light');S.world=world
bg=world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.255,.337,.405,1);bg.inputs['Strength'].default_value=.16
key=soft('Studio / window',(-535,-350,837),(0,0,290),13,(.91,.946,1),506)
key.data.shape='RECTANGLE';key.data.size_y=1.15
fill=soft('Studio / right strip',(860,-301,430),(200,0,313),3.1,(.925,.91,.88),146)
fill.data.shape='RECTANGLE';fill.data.size_y=.89
rim=soft('Studio / warm edge',(-114,445,840),(140,0,350),11,(1,.839,.606),360)
rim.data.shape='RECTANGLE';rim.data.size_y=.7
soft('Studio / bounce',(345,-821,343),(31,15,205),2.4,(.82,.899,1),615)
sun=soft('Studio / daylight',(-810,137,1147),(-355,975,187),44,(.72,.892,1),145)
sun.data.shape='RECTANGLE';sun.data.size_y=.28
for j in range(4):
    slat=block(R,'Studio / blind',(-490,595,372+j*173),(2400,21,86 if j!=1 else 63),dark,rot=(0,rad(17),0))
    slat.visible_camera=False;slat.visible_glossy=False;slat.hide_select=True
def camera(n,pos,at,lens,w,h):
    data=D.cameras.new(n);data.lens=lens;data.sensor_fit='HORIZONTAL';data.clip_start=.005;data.clip_end=50
    o=place(V,n,data,pos)
    o.rotation_euler=(mm(at)-mm(pos)).to_track_quat('-Z','Y').to_euler()
    data.dof.use_dof=True; data.dof.focus_distance=(mm(at)-mm(pos)).length
    data.dof.aperture_fstop={'01':8,'02':9,'03':16,'04':21,'05':17}[n[:2]]
    data.dof.aperture_blades=9
    if n.startswith('01'):data.dof.focus_distance-=.045
    return (o,w,h)
cams=[
    camera('01_Meridian',(611,-1570,568),(170,-20,293),86,1640,1920),
    camera('02_Travel',(269,-1560,469),(165,-12,293),79,1640,1920),
    camera('03_Sheave',(-231,-545,642),(0,0,535),84,1800,1480),
    camera('04_Optics',(471,-735,133),(328,-100,315),87,1840,1480),
    camera('05_Dimmer',(229,-375,263),(33,-12,33),53,1800,1320)]
def aim(k):
    S.camera,w,h=cams[k];S.render.resolution_x=w;S.render.resolution_y=h;S.render.resolution_percentage=100
    for name,(v,*_) in params.items():ctrl[name]=v
    if k==1: ctrl['Drop_mm']=183.;ctrl['Swing_deg']=0.;ctrl['Pitch_deg']=8.;ctrl['Fin_count']=6
    ctrl.update_tag();b.context.view_layer.update()
S.render.engine='CYCLES';S.cycles.samples=arg.samples;S.cycles.use_denoising=True;S.cycles.max_bounces=7
S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.011
S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGB';S.render.image_settings.color_depth='8'
S.view_settings.view_transform='AgX'
S.view_settings.look='AgX - Medium High Contrast'
S.render.filepath='//Meridian_'
S.render.film_transparent=False
S.render.use_file_extension=True
S.render.use_stamp=False
S.render.use_stamp_filename=False
S.render.use_stamp_note=False
S.frame_set(1)
aim(0)
b.context.view_layer.objects.active=ctrl;ctrl.select_set(True)
for screen in D.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type=='FILE_BROWSER' and space.params:
                # Clear unused storage behind the terminating byte of the UI path.
                space.params.directory=b'//'+b'.'*max(128,len(space.params.directory))
                space.params.directory=b'//'
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_start=.003
            sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
            sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=9
        if area.type=='PROPERTIES':
            try:area.spaces.active.context='OBJECT'
            except:pass
guide=D.texts.new('START HERE')
guide.write('MERIDIAN   /   counterbalanced study lamp\n\nSelect MERIDIAN   |   Controls > Object > Custom Properties.\nDrop_mm adjusts the carriage; the opposite weight rises.\nSwing_deg rotates the arm and Pitch_deg tips the hood.\nLight_pct adjusts LED output and the bronze dial.\nFin_count is the native array count.\n\n09 Power path: isolate this collection to inspect the schematic internal runs.\nU-return follows the carriage at half travel. The tan cord only carries weight.\nUse F12 to render. No external files or runtime scripts required.\nView 02 uses a second pose: Drop 183, Swing 0, Pitch 8, Fins 6.\n')
print('SCENE',b.app.version_string,len(D.objects),len(D.materials),len(D.cameras),list(b.utils.blend_paths()),flush=True)
print('POSE',tuple(round(v*1000,2) for v in head.matrix_world.translation),[round(p.co.z*1000,3) for p in (cord.data.splines[0].points[0],cord.data.splines[0].points[-1])],flush=True)
b.ops.wm.save_as_mainfile(filepath=str(dest/'Meridian.blend'),compress=True,relative_remap=False)
if arg.render:
    prefs=b.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX';prefs.refresh_devices()
        if any(device.type=='OPTIX' for device in prefs.devices):
            for device in prefs.devices:device.use=device.type=='OPTIX'
            S.cycles.device='GPU'
    except (RuntimeError,TypeError):pass
    print('RENDER_DEVICE',S.cycles.device,flush=True)
    for k in range(len(cams)):
        if str(k+1) not in arg.render:continue
        aim(k);S.render.resolution_percentage=arg.scale;S.render.filepath=str(dest/(S.camera.name+'.png'))
        print('VIEW',S.camera.name,list(ctrl.values()),flush=True)
        b.ops.render.render(write_still=True)



