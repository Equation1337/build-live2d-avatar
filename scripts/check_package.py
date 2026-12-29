"""Read-only Live2D bundle lint. Does not load native code or prove playback."""
import json,sys,struct,argparse,math
from pathlib import Path
def require(ok,msg):
    if not ok: raise ValueError(msg)
def check(manifest,atlas=None):
    root=manifest.resolve().parent
    def asset(rel):
        require(isinstance(rel,str) and rel and '\\' not in rel and ':' not in rel and not Path(rel).is_absolute() and '..' not in Path(rel).parts, 'bad relative path: '+str(rel))
        p=root
        for name in Path(rel).parts:
            require(name in {f.name for f in p.iterdir()}, 'missing or case mismatch: '+rel)
            p=p/name
            require(p.resolve().is_relative_to(root), 'external file: '+rel)
        require(p.is_file() and p.stat().st_size, 'empty asset: '+rel)
        return p
    def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
    data=read(manifest);refs=data['FileReferences'];sizes=[]
    with asset(refs['Moc']).open('rb') as f:require(f.read(4)==b'MOC3' and f.seek(0,2)>128,'bad moc header')
    require(refs.get('Textures'),'no textures')
    for tex in refs['Textures']:
        with asset(tex).open('rb') as f:p=f.read(26)
        require(p[:8]==b'\x89PNG\r\n\x1a\n' and p[12:16]==b'IHDR','bad PNG: '+tex)
        sizes.append(struct.unpack('>II',p[16:24]))
    params=[]
    if refs.get('DisplayInfo'):params=[i['Id'] for i in read(asset(refs['DisplayInfo'])).get('Parameters',[])]
    require(len(params)==len(set(params)),'duplicate display parameter id')
    unknown=set()
    def observe(pid):
        if params and pid not in params:unknown.add(pid)
    for key in ('Pose','UserData'):
        if refs.get(key):read(asset(refs[key]))
    for group in data.get('Groups',[]):
        if group.get('Target')=='Parameter':
            for p in group['Ids']:observe(p)
    for item in refs.get('Expressions',[]):
        for p in read(asset(item['File']))['Parameters']:observe(p['Id'])
    for motions in refs.get('Motions',{}).values():
        for item in motions:
            read(asset(item['File']))
            if item.get('Sound'):asset(item['Sound'])
    physics=0
    if refs.get('Physics'):
        ph=read(asset(refs['Physics']));chains=ph['PhysicsSettings'];physics=len(chains)
        for key,actual in [('PhysicsSettingCount',physics),('TotalInputCount',sum(len(x['Input']) for x in chains)),('TotalOutputCount',sum(len(x['Output']) for x in chains)),('VertexCount',sum(len(x['Vertices']) for x in chains))]:
            require(ph['Meta'][key]==actual,'wrong count: '+key)
        for c in chains:
            for i in c['Input']:observe(i['Source']['Id'])
            for o in c['Output']:
                require(0<o['VertexIndex']<len(c['Vertices']),'physics index in '+c['Id'])
                observe(o['Destination']['Id'])
    if atlas:
        boxes=[]
        for k,values in read(atlas).items():
            t,x,y,w,h,*_=values
            require(isinstance(t,int) and 0<=t<len(sizes),'texture index '+k)
            W,H=sizes[t]
            require(0<=x<x+w<=W and 0<=y<y+h<=H,'bounds: '+k)
            for n,a,b,c,d,e in boxes:
                require(t!=a or x+w<=b or b+d<=x or y+h<=c or c+e<=y,'overlap: '+k+' / '+n)
            boxes.append((k,t,x,y,w,h))
    usual='AngleX AngleY AngleZ EyeBallX EyeBallY EyeLOpen EyeROpen MouthOpenY MouthForm'.split()
    return dict(textures=sizes,physics=physics,display_ids=len(params),unlisted=sorted(unknown),check_in_runtime=['Param'+k for k in usual if 'Param'+k not in params])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('--atlas',type=Path)
    try:print(json.dumps(check(**vars(p.parse_args())),indent=2))
    except Exception as e:sys.exit('FAIL: '+str(e))
