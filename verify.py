"""Reopen a Meridian file in Blender and exercise its native controls in memory."""
import bpy as b, math, json, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as project
from math import pi
from collections import Counter
D=b.data; S=b.context.scene; O=D.objects
ctrl=O['MERIDIAN   |   Controls']; saved=dict(ctrl.items())
assert len(saved)==5
assert not D.libraries and not b.utils.blend_paths(absolute=True)
assert not D.actions and not any(t.use_module for t in D.texts)
assert len(D.cameras)==5
print('ENV',b.app.version_string,'objects',len(O),'materials',len(D.materials),'links',len(D.libraries),'paths',list(b.utils.blend_paths()),'actions',len(D.actions))
print('MODIFIERS',dict(Counter(m.type for o in O for m in o.modifiers)))
print('INITIAL',saved)
def update():
    ctrl.update_tag();b.context.view_layer.update()
    return b.context.evaluated_depsgraph_get()
def pose(**data):
    for k,v in data.items():ctrl[k]=v
    return update()
def eq(a,q,tol=0.000006):assert abs(a-q)<tol,(a,q)
def xyz(o):return o.matrix_world.translation*1000
def drivers():
    channels=[]
    for d in [*O,*D.curves,*D.lights,*(m.node_tree for m in D.materials if m.node_tree)]:
        if d.animation_data:
            for f in d.animation_data.drivers:
                assert f.is_valid and f.driver.is_valid,(d.name,f.data_path)
                channels.append((d.name,f.data_path))
    print('VALID_DRIVERS',len(channels))
    assert len(channels)==78
def height(o):return xyz(O[o]).z
update();drivers()
assert abs(height('Cork sole')-2.6)<.001
# The boot centre and lower edge of the mast outlet are separate fixed datums.
lowers=[];lengths=[];ends=[];errors=[]
def points(n,dg):
    ob=O[n].evaluated_get(dg)
    return [ob.matrix_world@v.co.xyz*1000 for v in ob.data.splines[0].points]
def testloop(step,dg):
    line=points('04 / U return',dg)
    L=sum((a-z).length for a,z in zip(line,line[1:]))
    lengths.append(L)
    bottom=min(a.z for a in line);lowers.append(bottom)
    e0=xyz(O['Fixed / boot']);e1=xyz(O['Moving / boot'])
    ends.append(max((line[0]-e0).length,(line[-1]-e1).length))
    errors.append(max(abs(line[1].x-e0.x),abs(line[-2].x-e1.x),abs(line[1].y-e0.y),abs(line[-2].y-e1.y)))
    if step in (0,68,183,194):print('U mm',step,'arc bottom',round(bottom,3),'length',round(L,4),'exit error',round(errors[-1],3))
    assert (line[1].z<line[0].z-30 and line[-2].z<line[-1].z-30)
    assert min(p.z for p in line)>92
    assert min(p.x for p in line)>42 and min(p.y for p in line)>-.001
    for a,z in zip(line[1:-2],line[2:-1]):
        eq((a-z).length,math.hypot(52,30)*math.sin(pi/128),.001)
for step in range(195):
    dg=pose(Drop_mm=float(step))
    testloop(step,dg)
    cord=O['Suspension / continuous'].evaluated_get(dg).data.splines[0].points
    low,hi=cord[0].co.z*1000,cord[-1].co.z*1000
    eq(low,229+step,.001);eq(hi,427-step,.001)
    eq(height('Elevation'),394-step,.001);eq(height('Balance'),151+step,.001)
    eq(height('Cord / end bush')+2,low,.002);eq(height('Cord / grommet')+4,hi,.002)
    eq(O['Sheave axis'].rotation_euler.y,step/63)
    eq(1076-low-hi+63*pi,420+63*pi,.002)
    if step in (0,68,97,183,194):
        print('DROP mm, head Z, weight Z, endpoints Z, pulley rad',step,round(height('Elevation'),2),round(height('Balance'),2),round(low,2),round(hi,2),round(O['Sheave axis'].rotation_euler.y,6))
print('TRAVEL 195/195')
print('U length min/max, connector and tangent errors (mm)',min(lengths),max(lengths),max(ends),max(errors))
eq(max(lengths),min(lengths),.001);eq(max(ends),0,.001);eq(max(errors),0,.001)
eq(max(lowers)-min(lowers),97,.001)
print('LOOP 195/195 / 97 mm return travel')
dg=pose(**saved)
def close(a,z):
    eq((a-z).length,0,.002)
s=O['Supply / textile'];close(s.matrix_world@s.data.splines[0].bezier_points[0].co*1000,points('01 / Mains in',dg)[0])
def in_box(n,p):
    obj=O[n];loc=obj.matrix_world.inverted()@(p*.001)
    for k in range(3):assert min(x[k] for x in obj.bound_box)<=loc[k]<=max(x[k] for x in obj.bound_box)
for n,k in [('01 / Mains in',-1),('02a / Dimmer control',0),('03 / Riser pair',0)]:
    in_box('02 / LED supply and dimmer',points(n,dg)[k])
in_box('08 / LED board',points('07 / Head feed',dg)[-1])
def alignment(dg):
    def end(name,i):return points(name,dg)[i]
    for a,z in [('03 / Riser pair','04 / U return'),('04 / U return','05 / Stationary core'),('05 / Stationary core','06 / Arm pair'),('06 / Arm pair','07 / Head feed')]:
        close(end(a,-1),end(z,0))
for i in range(111):
    dg=pose(Swing_deg=float(i-55),Pitch_deg=float(i%61-18),Drop_mm=float((7*i)%195))
    alignment(dg)
print('POWER PATH / 111 yaw positions with mixed pitch and travel, both joint centres continuous')
pose(**saved)
for a in [-55.,-23.,0.,55.]:
    for t in [-18.,0.,31.,42.]:
        dg=pose(Swing_deg=a,Pitch_deg=t)
        eq(O['Elevation'].rotation_euler.y,-math.radians(t));eq(O['Azimuth'].rotation_euler.z,math.radians(a))
        eq(xyz(O['Elevation']).x,95+252*math.cos(math.radians(a)),.002)
        eq(xyz(O['Elevation']).y,252*math.sin(math.radians(a)),.002)
for light in [0.,50.,100.]:
    dg=pose(Light_pct=light)
    eq(O['Light / reading pool'].data.energy,.086*light)
    eq(O['Dimming spindle'].rotation_euler.z,3.926990817-light*.0471238898)
    val=D.materials['11 / Opal diffuser'].node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value
    eq(val,.132*light)
    print('POWER',light,round(O['Light / reading pool'].data.energy,2),round(val,2))
for n in range(4,14):
    dg=pose(Fin_count=n)
    f=O['Heatsink / discs'].evaluated_get(dg)
    assert f.modifiers[-1].count==n
    eq(f.modifiers[-1].constant_offset_displace.z*(n-1),.032)
    # Count connected islands after bevel and array, independent of tessellation.
    parents=list(range(len(f.data.vertices)))
    def root(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]];i=parents[i]
        return i
    for edge in f.data.edges:
        a1,a2=edge.vertices;parents[root(a1)]=root(a2)
    groups={}
    for i,vt in enumerate(f.data.vertices):groups.setdefault(root(i),[]).append(vt.co.z)
    assert len(groups)==n,(n,len(groups))
    extents=sorted((min(g),max(g)) for g in groups.values())
    for j,(low,high) in enumerate(extents):
        eq((low+high)/2,.032*j/(n-1))
        if j:assert low>extents[j-1][1]
print('PITCH/SWING 16/16; ARRAY 4-13, 32mm span')
pose(**saved)
for c in D.cameras:
    cam=O[c.name]
    if c.name.startswith('02'):pose(Drop_mm=183.,Swing_deg=0.,Pitch_deg=8.,Fin_count=6)
    if c.name.startswith(('01','02')):
        coords=[project(S,cam,o.matrix_world@Vector(x)) for o in O if o.type=='MESH' and not o.name.startswith('Studio') for x in o.bound_box]
        print('FRAMING',c.name,tuple(round(f(i[j] for i in coords),3) for j in (0,1) for f in (min,max)))
    pose(**saved)
# Interference tests use the post-modifier surfaces. Designed seats and bearings are excluded.
from mathutils.bvhtree import BVHTree
def tree(o,dg,transform=None):
    eo=o.evaluated_get(dg)
    me=eo.to_mesh()
    try:
        mat=transform if transform is not None else eo.matrix_world
        vv=[mat@v.co for v in me.vertices]
        ff=[list(f.vertices) for f in me.polygons]
        return BVHTree.FromPolygons(vv,ff,all_triangles=False)
    finally:eo.to_mesh_clear()
dg=pose(**saved)
targets=[o for o in O if o.name.startswith(('Yoke / angled','Yoke / rail','Yoke / elbow','Yoke / cap','Trunnion / bridge','Yoke / pivot'))]
housings=[o for o in O if o.name.startswith(('Canopy / enamel','Canopy / rolled hem','Canopy / lower pinstripe'))]
assert len(targets)==11 and len(housings)==3
base_t=[(o.name,tree(o,dg)) for o in targets]
clashes=[]
for angle in range(-18,43):
    dg=pose(Pitch_deg=float(angle))
    for o in housings:
        tr=tree(o,dg)
        for nm,t in base_t:
            if t.overlap(tr):clashes.append((angle,nm,o.name))
print('FORK / HOOD',len(clashes),clashes[:2],clashes[-2:])
dg=pose(**saved)
supply=O['Supply / textile'].evaluated_get(dg)
cable=supply.to_mesh()
zmin=min(p.co.z for p in cable.vertices)*1000
supply.to_mesh_clear()
print('SUPPLY / lowest (mm)',round(zmin,4))
assert not clashes and zmin>=-.02
assert tree(O['Power ferrule'],dg).overlap(tree(O['Cast plinth'],dg))
assert tree(O['Supply / textile'],dg).overlap(tree(O['Power ferrule'],dg))
print('PASS / 61 pitches and power entry')
# Parallel legs clear the fixed mast, guide, weight, and carriage for every drop.
fixed=[O[a] for a in ('Mast / box section','Carriage guide','Mast / edge fillet','Rail bracket','Inset / vertical rule','Recessed plateau','Dimmer crown')]
mobile=[o for o in O if o.name.startswith(('Saddle /','Carriage /','Gauge /','Cord / fixing','Cord / grommet','Swivel / seat','Pendulum / shell','Suspension / continuous'))]
static=[(o.name,tree(o,dg)) for o in fixed]
connectors=[(o.name,tree(o,dg)) for o in O if o.name.startswith(('Power /','Fixed /','Outlet /','Socket /'))]
# Extra samples at the former flange conflict and both limits.
for i in [0,1,12,18,20,21,22,23,24,25,26,27,28,29,30,31,32,38,47,63,68,94,132,175,183,193,194]:
    dg=pose(Drop_mm=float(i))
    loop=tree(O['04 / U return'],dg)
    moving=[(o.name,tree(o,dg)) for o in mobile]
    for label,ob in static+moving:
        assert not ob.overlap(loop),(label,i)
    for boot in ('Fixed / boot','Moving / boot'):
        assert loop.overlap(tree(O[boot],dg)),(boot,i)
    for k,stand in connectors:
        for nm,ob in moving:
            assert not stand.overlap(ob),(nm,k,i)
print('LOOP / 27 mesh poses clear of sampled parts, both boot seats engaged, fixed outlet checked against moving carriage')
dg=pose(**saved)
assert tree(O['Optics / carrier'],dg).overlap(tree(O['Optics / reflector core'],dg))
assert tree(O['Optics / carrier'],dg).overlap(tree(O['Head / spindle'],dg))
assert saved=={'Drop_mm':68.0, 'Pitch_deg':31.0, 'Swing_deg':-23.0, 'Light_pct':72.0, 'Fin_count':9}
assert S.camera.name=='01_Meridian'
assert not any(i.source in ('TILED','FILE','MOVIE','SEQUENCE') for i in D.images)
# Exercise a complete target configuration. Heights use world coordinates.
dg=pose(Drop_mm=150.,Swing_deg=0.,Pitch_deg=15.,Fin_count=11,Light_pct=50.)
eq(height('Elevation'),244.,.001);eq(height('Balance'),301.,.001)
eq(O['Sheave axis'].rotation_euler.y,150/63);eq(O['Light / reading pool'].data.energy,4.30)
assert O['Heatsink / discs'].evaluated_get(dg).modifiers[-1].count==11
print('TASK drop=150 head_z=244 weight_z=301 angle_rad=2.38095 fins=11 watts=4.30')
pose(**saved)
print('PASS / controls, file dependencies, motion, optical carrier and array')


