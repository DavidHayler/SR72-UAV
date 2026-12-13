import numpy as np, trimesh, manifold3d as m3
def load(path):
    t=trimesh.load(path,process=True)
    t.merge_vertices()
    mesh=m3.Mesh(vert_properties=np.asarray(t.vertices,np.float32),tri_verts=np.asarray(t.faces,np.uint32))
    mesh.merge()
    M=m3.Manifold(mesh)
    return M,t
def to_trimesh(M):
    g=M.to_mesh(); return trimesh.Trimesh(g.vert_properties[:,:3],g.tri_verts,process=False)
