"""Produce Cubism art meshes from atlas rectangles and a custom deformation function.
Use the external writer pinned in references/runtime.md on PYTHONPATH.
"""
from pathlib import Path
import json,math
import numpy as np
from autorig.build import RigBuilder,ArtMeshSpec,Mesh
from moc3.io import Moc3

def canvas(width,height,ppu):
    if min(width,height,ppu)<=0:raise ValueError('invalid canvas')
    b=RigBuilder(width,height,ppu)
    b.canvas.canvas_width=width;b.canvas.canvas_height=height
    b.canvas.origin_x=width/2;b.canvas.origin_y=height/2
    return b

def rectangle(row,nx,ny,texture_size=(4096,4096)):
    t,u,v,w,h,x0,y0,x1,y1=row
    tw,th=texture_size
    if min(nx,ny)<1 or (nx+1)*(ny+1)>32767:raise ValueError('grid')
    if not (0<=u<u+w<=tw and 0<=v<v+h<=th and x0<x1 and y0<y1):raise ValueError('layout')
    s,f=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,ny+1))
    s=s.ravel();f=f.ravel()
    verts=np.column_stack([x0+(x1-x0)*s,y0+(y1-y0)*f])
    uv=np.column_stack([(u+w*s)/tw,1-(v+h*f)/th])
    a=np.arange((ny+1)*(nx+1)).reshape(ny+1,nx+1)[:-1,:-1].ravel()
    idx=np.stack([a,a+nx+1,a+1,a+1,a+nx+1,a+nx+2],1)
    return Mesh(verts,uv,idx.astype('H').ravel()),t

def export(builder,destination,masks=None,opacity=None):
    """Indices in masks refer to mesh insertion order. A source may drive multiple masks."""
    masks=masks or {};opacity=opacity or {}
    out=Path(destination)
    if out.exists():raise FileExistsError(out)
    count=len(builder.meshes)
    for seq in (builder.meshes,builder.params,builder.parts):
        names=[getattr(item,'pid',getattr(item,'name','')) for item in seq]
        if len(names)!=len(set(names)) or not all(n and n.isascii() and len(n)<64 for n in names):
            raise ValueError('use unique short ASCII IDs')
    m=builder.build();s=m.sections
    s['art_mesh_src.drawable_flag']=[4]*count
    s['mask_src.art_mesh_idx']=list(masks.values());m.set_count('masks',len(masks))
    for j,(n,source) in enumerate(masks.items()):
        if not 0<=source<count or not 0<=n<count or source==n:raise ValueError('mask ID')
        s['art_mesh_src.mask_len'][n]=1;s['art_mesh_src.mask_off'][n]=j
    for n,values in opacity.items():
        z=s['art_mesh_src.keyform_off'][n]
        if len(values)!=s['art_mesh_src.key_len'][n] or not all(0<=v<=1 for v in values):raise ValueError('opacity key count or range')
        s['art_mesh_key_src.opacity'][z:z+len(values)]=values
    data=m.to_bytes()
    if Moc3.from_bytes(data).get_count('art_meshes')!=count:raise ValueError('roundtrip')
    with out.open('xb')as f:f.write(data)
    return m

def example(layout,name,width,height,ppu,destination):
    """Compile one isolated texture region to exercise canvas scale and movement."""
    b=canvas(width,height,ppu)
    i=b.add_param('ParamAngleX',-30,30,0,[-30.,0.,30.])
    mesh,tex=rectangle(layout[name],8,8)
    def form(cell):
        x,y=mesh.verts.T
        return np.column_stack([(x-width*.5+.035*width*(cell[0]-1))/ppu,(height*.5-y)/ppu])
    b.add_mesh(ArtMeshSpec('Plane',mesh,b.add_part('PartA'),texture_no=tex,bound_params=[i],deform=form))
    return export(b,destination)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('layout',type=Path);p.add_argument('name');p.add_argument('destination')
    p.add_argument('--width',type=int,required=True);p.add_argument('--height',type=int,required=True)
    p.add_argument('--ppu',type=float,required=True)
    a=p.parse_args()
    example(json.loads(a.layout.read_text(encoding='utf-8-sig')),a.name,a.width,a.height,a.ppu,a.destination)
