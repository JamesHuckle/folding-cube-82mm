import trimesh, numpy as np
m=trimesh.load('original/obj1.stl'); k=trimesh.load('original/obj2.stl')
c=np.array([41.014,41.136])
# thread: vertices in thread band, fit pitch by phase concentration
v=m.vertices; r=np.linalg.norm(v[:,:2]-c,axis=1)
sel=(r>2.5)&(r<3.55)&(v[:,2]>1.6)&(v[:,2]<9.6); tv=v[sel]; rr=r[sel]
phi=np.arctan2(tv[:,1]-c[1],tv[:,0]-c[0])
crest=rr<2.62  # innermost points (minor dia of internal thread)
best=None
for P in np.arange(1.0,1.6,0.0005):
    for hand in (1,-1):
        ph=2*np.pi*(tv[crest,2]-hand*P*phi[crest]/(2*np.pi))/P
        R=abs(np.mean(np.exp(1j*ph)))
        if best is None or R>best[0]: best=(R,P,hand)
print('thread pitch fit: concentration %.4f pitch %.4f mm hand %s'%(best[0],best[1],'right' if best[2]==1 else 'left'))
print('thread minor dia %.3f major dia %.3f (from vertex radii in band)'%(2*rr.min(),2*rr.max()))
print('thread depth from outer face: hole ends at z ~', round(v[(r<3.6)&(v[:,2]>0.5)][:,2].max(),3))
print('countersink: r at z=0', round(r[(v[:,2]<0.01)&(r<5)].max(),3))
# face tile clusters
parts=k.split(only_watertight=False)
cent=np.array([p.bounds.mean(0)[:2] for p in parts])
# panel grid by 84 pitch approx
keys={}
for i,cc in enumerate(cent):
    col=int(cc[0]//83); row=int(cc[1]//84.5)
    keys.setdefault((col,row),[]).append(i)
for kk in sorted(keys):
    ids=keys[kk]; pts=np.vstack([parts[i].bounds for i in ids])
    print('net cell',kk,'tiles',len(ids),'cluster centre',((pts.min(0)+pts.max(0))/2)[:2].round(3),'span',(pts.max(0)-pts.min(0))[:2].round(3))
print('panel thickness (white body max z away from boss):', m.vertices[r>20][:,2].max())
