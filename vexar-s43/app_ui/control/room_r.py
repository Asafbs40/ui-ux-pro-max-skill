import bpy,sys,math,json,os
from mathutils import Vector,Matrix,Euler
OUT,W,H,SPP=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); SRC=sys.argv[5]
bpy.ops.wm.open_mainfile(filepath=SRC); sc=bpy.context.scene
DROP=('wire_','springs','servo','pod_','chassis','esp','motor','bat','drv','harness','gear')
for o in list(bpy.data.objects):
    if o.type!='MESH' or o.name.startswith(DROP): bpy.data.objects.remove(o); continue
bpy.context.view_layer.update()
K=.645; T=bpy.data.objects.new('track',None); sc.collection.objects.link(T); big=[]
for o in list(bpy.data.objects):
    if o is T: continue
    b=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(v.x for v in b)-min(v.x for v in b)>6.6 or max(v.y for v in b)-min(v.y for v in b)>3.2 or max(v.z for v in b)<-.05: big.append(o.name); bpy.data.objects.remove(o); continue
    if o.parent is None: o.parent=T
print('dropped big',big)
T.scale=(K,)*3; T.location=(-3*K,-1.25*K,.60)
def mat(n,c,r=.5,m=0,e=0,coat=0,noise=0):
    M=bpy.data.materials.new(n); M.use_nodes=True; P=M.node_tree.nodes['Principled BSDF']; P.inputs['Base Color'].default_value=(*c,1); P.inputs['Roughness'].default_value=r; P.inputs['Metallic'].default_value=m; P.inputs['Coat Weight'].default_value=coat
    if e: P.inputs['Emission Color'].default_value=(*c,1); P.inputs['Emission Strength'].default_value=e
    if noise:
        N=M.node_tree.nodes; L=M.node_tree.links; t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=noise; t.inputs['Detail'].default_value=8; b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.12; b.inputs['Distance'].default_value=.004; L.new(t.outputs[0],b.inputs['Height']); L.new(b.outputs[0],P.inputs['Normal'])
    return M
top=mat('top',(.020,.023,.028),.34,0,0,.25,220); under=mat('under',(.012,.013,.016),.5); leather=mat('leather',(.026,.028,.033),.42,0,0,.1,140); metal=mat('metal',(.42,.44,.47),.28,1); black=mat('black',(.01,.011,.013),.25); glass=mat('scr',(.004,.006,.010),.12,0,0,.6)
blue=mat('blue',(0,.24,1),.4,0,9); white=mat('white',(1,.96,.9),.4,0,7); rug=mat('rug',(.030,.034,.041),.95,0,0,0,400); wall=mat('wall',(.045,.049,.056),.75,0,0,0,60)
wood=mat('wood',(.030,.034,.040),.42,.3); volt=mat('volt',(.77,1,0),.4,0,6); silver=mat('silver',(.64,.67,.72),.3,1)
def rr(w,h,r,n=14):
    P=[]
    for cx,cy,a in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)): P+=[(cx+r*math.cos(math.radians(a+90*i/n)),cy+r*math.sin(math.radians(a+90*i/n))) for i in range(n+1)]
    return P
def obj(n,v,f,m,bev=0,sub=0,smooth=True):
    me=bpy.data.meshes.new(n); me.from_pydata(v,[],f); me.update(); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=4; b.limit_method='ANGLE'; b.harden_normals=True
    if sub: s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub
    return o
def ring(n,a,b,z0,z1,m,bev=.012):
    k=len(a); v=[(*p,z) for z in(z0,z1) for q in(a,b) for p in q]; f=[]
    for i in range(k):
        j=(i+1)%k; A=lambda l,i:l*k+i
        f+=[(A(2,i),A(2,j),A(3,j),A(3,i)),(A(0,j),A(0,i),A(1,i),A(1,j)),(A(0,i),A(0,j),A(2,j),A(2,i)),(A(1,j),A(1,i),A(3,i),A(3,j))]
    return obj(n,v,f,m,bev)
def slab(n,p,z0,z1,m,bev=.01):
    k=len(p); return obj(n,[(*q,z0) for q in p]+[(*q,z1) for q in p],[tuple(range(k))[::-1],tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)],m,bev)
TW,TH,IW,IH=6.1,3.30,4.02,1.92; Z=.745
ring('table',rr(TW,TH,.16),rr(IW,IH,.20),Z-.055,Z,top)
ring('edge',rr(TW-.05,TH-.05,.14),rr(TW-.12,TH-.12,.11),Z-.078,Z-.058,blue,0)
ring('inner',rr(IW+.006,IH+.006,.20),rr(IW-.014,IH-.014,.19),Z-.02,Z+.004,blue,0)
slab('own',[(TW/2-.03,-TH/2+.18),(TW/2-.018,-TH/2+.18),(TW/2-.018,TH/2-.18),(TW/2-.03,TH/2-.18)],Z-.083,Z-.056,volt,0)
slab('ownt',[(TW/2-.13,-.62),(TW/2-.115,-.62),(TW/2-.115,.62),(TW/2-.13,.62)],Z,Z+.002,volt,0)
ring('skirt',rr(TW-.9,TH-.9,.12),rr(TW-1.0,TH-1.0,.08),0,Z-.055,under)
slab('bed',rr(IW,IH,.20),.50,.585,under)
slab('floor',[(-9,-9),(9,-9),(9,7),(-9,7)],-.05,0,mat('fl',(.030,.032,.036),.30,0,0,0,18),0)
slab('rug',rr(9.0,6.2,.25),0,.012,rug,.004); ring('rugl',rr(9.06,6.26,.28),rr(9.0,6.2,.25),0,.014,silver,0)
# back wall: slats, a light line, a window to the hangar
slab('wall',[(-9,4.6),(9,4.6),(9,4.8),(-9,4.8)],0,4,wall,0)
PW=2.05
for i in range(-46,47):
    if abs(i*.14)>PW+.1: slab('slat',[(i*.14-.035,4.52),(i*.14+.035,4.52),(i*.14+.035,4.6),(i*.14-.035,4.6)],.12,3.6,wood,.006)
slab('panel',[(-PW,4.50),(PW,4.50),(PW,4.6),(-PW,4.6)],.12,3.6,mat('panel',(.012,.014,.017),.38),.01)
for sx in(-1,1):
    slab('pl',[(sx*(PW+.05)-.011,4.49),(sx*(PW+.05)+.011,4.49),(sx*(PW+.05)+.011,4.56),(sx*(PW+.05)-.011,4.56)],.12,3.6,blue,0)
LOGO='/home/user/ui-ux-pro-max-skill/vexar-s43/brand/src/v2/lockup_on_dark.png'
im=bpy.data.images.load(LOGO); LW=3.2; LH=LW*im.size[1]/im.size[0]; LZ=1.62
lm=bpy.data.materials.new('logo'); lm.use_nodes=True; N=lm.node_tree.nodes; L=lm.node_tree.links; N.clear()
ti=N.new('ShaderNodeTexImage'); ti.image=im; em=N.new('ShaderNodeEmission'); em.inputs[1].default_value=1.15; tr=N.new('ShaderNodeBsdfTransparent'); mx=N.new('ShaderNodeMixShader'); ou=N.new('ShaderNodeOutputMaterial')
L.new(ti.outputs[0],em.inputs[0]); L.new(ti.outputs[1],mx.inputs[0]); L.new(tr.outputs[0],mx.inputs[1]); L.new(em.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],ou.inputs[0])
lo=obj('logo',[(-LW/2,4.47,LZ-LH/2),(LW/2,4.47,LZ-LH/2),(LW/2,4.47,LZ+LH/2),(-LW/2,4.47,LZ+LH/2)],[(0,1,2,3)],lm,0,0,False)
uv=lo.data.uv_layers.new(); 
for k,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[k].uv=c
slab('cove',[(-6,4.50),(6,4.50),(6,4.52),(-6,4.52)],.03,.06,white,0)
def chair(x,y,a,big=False):
    R=Matrix.Translation((x,y,0))@Matrix.Rotation(a,4,'Z'); L=[]   # faces +Y
    def box(cx,cy,cz,w,d,h,m,bev,rx=0,sub=0):
        v=[(sx*w/2,sy*d/2,sz*h/2) for sz in(-1,1) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]
        o=obj('ch',v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,bev); o.matrix_world=R@Matrix.Translation((cx,cy,cz))@Matrix.Rotation(rx,4,'X'); return o
    s=1.1 if big else 1
    box(0,0,.47,.54*s,.52,.10,leather,.045)
    # curved back
    nx,nz=12,12; v=[];hb=(.74 if big else .62)
    for side in(0,1):
        for j in range(nz+1):
            t=j/nz; w=(.25+.035*math.sin(t*2.6))*s*(1-.20*max(0,t-.75)/.25); z=.50+hb*t
            for i in range(nx+1):
                u=2*i/nx-1; v.append((u*w,-.255-.13*t**1.3+.085*u*u+(-.055 if side else .0)+(.018*math.sin(t*math.pi*5) if not side else 0)*(1-u*u),z))
    q=(nx+1)*(nz+1); f=[]
    for j in range(nz):
        for i in range(nx): a0=j*(nx+1)+i; f+=[(a0,a0+1,a0+nx+2,a0+nx+1),(q+a0+1,q+a0,q+a0+nx+1,q+a0+nx+2)]
    E=[i for i in range(nx+1)]+[(j+1)*(nx+1)+nx for j in range(nz)]+[nz*(nx+1)+i for i in range(nx-1,-1,-1)]+[j*(nx+1) for j in range(nz-1,0,-1)]
    for i in range(len(E)): a0,b0=E[i],E[(i+1)%len(E)]; f.append((b0,a0,q+a0,q+b0))
    o=obj('back',v,f,leather,0,1); o.matrix_world=R
    for sx in(-1,1):
        box(sx*.305*s,-.02,.665,.055,.32,.028,black,.012); box(sx*.305*s,-.06,.56,.022,.05,.20,metal,.006)
    def cyl(p,q_,r,m):
        bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=(Vector(q_)-Vector(p)).length,vertices=20); c=bpy.context.object; d=Vector(q_)-Vector(p); c.matrix_world=R@Matrix.Translation((Vector(p)+Vector(q_))/2)@d.to_track_quat('Z','Y').to_matrix().to_4x4(); c.data.materials.append(m); bpy.ops.object.shade_smooth()
    cyl((0,0,.10),(0,0,.44),.028,metal)
    for k in range(5): an=k*2*math.pi/5+.3; cyl((0,0,.10),(.30*math.cos(an),.30*math.sin(an),.065),.016,metal); cyl((.30*math.cos(an)-.015,.30*math.sin(an),.03),(.30*math.cos(an)+.015,.30*math.sin(an),.03),.03,black)
# 12 seats: owner near the viewer, eleven teammates
far=[(x,1,180) for x in(-1.90,-.95,0,.95,1.90)]
S=[]
X=(2.35,1.41,.47,-.47,-1.41,-2.35)
for x in X: S.append((x,TH/2+.20,180,(x,TH/2-.36)))
for x in X: S.append((x,-(TH/2+.20),0,(x,-(TH/2-.36))))
S.append((TW/2+.26,0,90,(TW/2-.50,0)))   # the owner, alone at the right end
quads=[];heads=[]
for i,(x,y,a,(px,py)) in enumerate(S):
    own=i==12; chair(x,y,math.radians(a),own)
    w,h=(.72,.36) if own else (.56,.34); A=math.radians(a); ax=Vector((math.cos(A),math.sin(A),0)); ay=Vector((-math.sin(A),math.cos(A),0)); c=Vector((px,py,0))
    side=abs(a)==90
    P=rr(w,h,.03,5); P=[tuple((c+ax*u+ay*v_).xy) for u,v_ in P]; slab('bez',P,Z,Z+.010,black,.003)
    P=rr(w-.03,h-.03,.02,5); P=[tuple((c+ax*u+ay*v_).xy) for u,v_ in P]; slab('scr',P,Z+.010,Z+.0115,glass,0)
    # picture on the screen is always upright for the viewer
    hw,hh=((h-.03)/2,(w-.03)/2) if side else ((w-.03)/2,(h-.03)/2)
    quads.append([c+Vector((-hw,hh,Z+.012)),c+Vector((hw,hh,Z+.012)),c+Vector((hw,-hh,Z+.012)),c+Vector((-hw,-hh,Z+.012))]); R=Matrix.Translation((x,y,0))@Matrix.Rotation(A,4,'Z'); heads.append(R@Vector((0,-.38,1.24 if own else 1.14)))
for o in list(bpy.data.lights): bpy.data.lights.remove(o)
def area(loc,to,sx,sy,e,c=(1,1,1)):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=e; l.color=c; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False
area((0,.1,3.3),(0,0,0),3.6,1.3,175,(.96,.98,1)); area((-5.2,2.4,3.2),(0,0,.5),1.2,3,120,(.80,.88,1)); area((5.2,2.4,3.2),(0,0,.5),1.2,3,120,(.80,.88,1)); area((0,-5.5,3.6),(0,0,.5),5,1,110,(.92,.96,1)); area((0,3.6,3.5),(0,4.6,.8),8,.3,70,(.86,.92,1))
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.025,.035,1); w.node_tree.nodes['Background'].inputs[1].default_value=.6; sc.world=w
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=35; cam.clip_end=100; cam.clip_start=.05
co.location=(.24,-6.5,6.1); co.rotation_euler=(Vector((.24,.62,.42))-co.location).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=SPP; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=6; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.sample_clamp_indirect=4
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=W,H,100; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.55; sc.render.threads_mode='AUTO'; sc.render.use_compositing=False; sc.use_nodes=False
bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view as w2c
pr=lambda p:[round(w2c(sc,co,p).x,5),round(1-w2c(sc,co,p).y,5)]
json.dump({'logo':[pr(Vector(v)) for v in ((-LW/2,4.47,LZ+LH/2),(LW/2,4.47,LZ+LH/2),(LW/2,4.47,LZ-LH/2),(-LW/2,4.47,LZ-LH/2))],'quads':[[pr(p) for p in q] for q in quads],'heads':[pr(h) for h in heads]},open(os.path.splitext(OUT)[0]+'.json','w'))
sc.render.image_settings.file_format='JPEG' if OUT.endswith('jpg') else 'PNG'; sc.render.image_settings.quality=94; sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
