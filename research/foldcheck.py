import trimesh, numpy as np, manifold3d as mf
def to_mf(t): return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices,np.float32),tri_verts=np.asarray(t.faces,np.uint32)))
m=trimesh.load('original/obj1.stl'); W=to_mf(m)
centres={'A':(41.1,41.1),'B':(122.312,41.1),'C':(41.1,122.312),'D':(125.1,125.312),'E':(206.312,125.312),'F':(206.312,44.1)}
S=82.2
def local(name,lo=0.6,hi=81.6):
    cx,cy=centres[name]
    box=mf.Manifold.cube([hi-lo,hi-lo,20]).translate([cx-41.1+lo,cy-41.1+lo,-1])
    p=W^box
    return p.translate([-(cx-41.1),-(cy-41.1),0])   # face-local a,b,d coords (d = z_net)
# face-local (a,b,d) -> cube: as 4x4 affine
def aff(rows,off): M=np.zeros((3,4)); M[:,:3]=rows; M[:,3]=off; return M
base={'A':aff([[1,0,0],[0,1,0],[0,0,1]],[0,0,0]),
      'B':aff([[0,0,-1],[0,1,0],[1,0,0]],[S,0,0]),
      'C':aff([[1,0,0],[0,0,-1],[0,1,0]],[0,S,0]),
      'E':aff([[0,1,0],[1,0,0],[0,0,-1]],[0,0,S]),
      'D':aff([[0,1,0],[0,0,1],[1,0,0]],[0,0,0]),
      'F':aff([[0,0,1],[1,0,0],[0,1,0]],[0,0,0])}
def compose(P,M):  # apply P after M (both 3x4)
    P4=np.vstack([P,[0,0,0,1]]); M4=np.vstack([M,[0,0,0,1]]); return (P4@M4)[:3]
# cyclic perms of (X,Y,Z)=(x,y,S-z) for red corner
T=aff([[1,0,0],[0,1,0],[0,0,-1]],[0,0,S])  # (x,y,z)->(X,Y,Z) and is its own inverse
perms={'derived':np.eye(3),'cycle1':np.array([[0,1,0],[0,0,1],[1,0,0]]),'cycle2':np.array([[0,0,1],[1,0,0],[0,1,0]])}
loc={n:local(n) for n in centres}
for pname,Pm in perms.items():
    Pa=compose(T,compose(aff(Pm,[0,0,0]),T))
    placed={}
    for n in centres:
        M=base[n] if n in 'ABC' else compose(Pa,base[n])
        placed[n]=loc[n].transform(M)
    names=list(placed); tot=0; pairs=[]
    for i in range(6):
        for j in range(i+1,6):
            v=(placed[names[i]]^placed[names[j]]).volume()
            tot+=v
            if v>0.5: pairs.append((names[i]+names[j],round(v,1)))
    u=placed['A']
    for n in names[1:]: u=u+placed[n]
    bb=u.bounding_box()
    print(f'{pname:8s} total pairwise overlap {tot:8.1f} mm3  pairs>0.5: {pairs}  union bbox {np.round(bb,2).tolist()}')
