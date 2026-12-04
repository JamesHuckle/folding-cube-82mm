import trimesh, numpy as np
m=trimesh.load('original/obj1.stl')
full=trimesh.util.concatenate([m,trimesh.load('original/obj2.stl')])
# boss centre
s=m.section(plane_origin=[0,0,13.5],plane_normal=[0,0,1]); d=s.discrete
for p in d: print('z13.5 loop centre',p[:,:2].mean(0).round(3),'r min/max',np.ptp(p[:,0])/2)
c=np.array(d[0][:,:2].mean(0))
print('boss vertex z max',m.vertices[np.linalg.norm(m.vertices[:,:2]-c,axis=1)<15][:,2].max())
for z in np.arange(0.1,14.0,0.25):
    s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    out=[]
    for p in s.discrete:
        r=np.linalg.norm(p[:,:2]-c,axis=1)
        if r.max()<20: out.append((round(r.min(),3),round(r.max(),3),len(p)))
    print(f'z={z:5.2f}',sorted(out))
# thread pitch: radius at fixed angle along z via ray casting from axis outward
for name,rmin in (('inner',0.0),):
    pass
# panel thickness and outline sizes
for z in (0.05,0.3,0.5,0.7,1.0,2.0,3.0,3.8,3.95):
    s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    boxes=[]
    for p in s.discrete:
        sz=np.ptp(p[:,:2],axis=0)
        if sz.min()>30: boxes.append((p[:,:2].min(0).round(2).tolist(),sz.round(2).tolist()))
    print('z',z,'big loops',len(boxes),boxes[:7])
