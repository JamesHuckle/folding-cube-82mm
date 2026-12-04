import trimesh, numpy as np, re
from lxml import etree
ns={'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
t=etree.parse('original/unz/3D/3dmodel.model')
for obj in t.findall('.//m:object',ns):
    mesh=obj.find('m:mesh',ns)
    if mesh is None: continue
    v=np.array([[float(x.get(a)) for a in 'xyz'] for x in mesh.find('m:vertices',ns)])
    f=np.array([[int(x.get(a)) for a in ('v1','v2','v3')] for x in mesh.find('m:triangles',ns)])
    m=trimesh.Trimesh(v,f,process=True)
    print('object',obj.get('id'),'verts',len(v),'faces',len(f),'watertight',m.is_watertight,'vol',round(m.volume,1))
    print('  bounds',m.bounds.round(3).tolist())
    parts=m.split(only_watertight=False)
    print('  bodies',len(parts))
    for i,p in enumerate(sorted(parts,key=lambda p:tuple(p.bounds[0]))[:40]):
        b=p.bounds; print('   ',i,'min',b[0].round(2).tolist(),'size',(b[1]-b[0]).round(2).tolist(),'vol',round(p.volume,1))
    m.export(f'original/obj{obj.get("id")}.stl')
    # z histogram of vertices
    zs,c=np.unique(v[:,2].round(2),return_counts=True)
    print('  z levels',list(zip(zs.tolist(),c.tolist()))[:60])
