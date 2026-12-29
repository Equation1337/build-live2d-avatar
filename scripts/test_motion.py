"""Run the actual Cubism drawable update via live2d-py 1.1.1. Trusted inputs only."""
import argparse,json,math,sys,os
from pathlib import Path
from check_package import check
def run(path,targets):
    check(path)
    import glfw,live2d
    if not glfw.init():raise RuntimeError('No desktop GL context')
    glfw.window_hint(glfw.VISIBLE,glfw.FALSE)
    win=glfw.create_window(768,768,'Parameter probe',None,None)
    if not win:raise RuntimeError('GL creation failed')
    glfw.make_context_current(win);live2d.init();live2d.glInit()
    try:
        os.chdir(path.parent)
        m=live2d.Model();m.LoadModelJson('./'+path.name,True);m.Resize(768,768)
        m.SetAutoBlink(False);m.SetAutoBreath(False)
        ids=m.GetDrawableIds();params=m.GetParamIds()
        if len(set(ids))!=len(ids) or not ids:raise ValueError('empty or duplicate drawable IDs')
        missing=set(targets)-set(params)
        if missing:raise ValueError('requested parameters absent: '+str(sorted(missing)))
        def sample(active='',value=0):
            m.Update(1/30)
            for p in params:m.SetParamById(p,value if p==active else m.GetParamDefaultById(p))
            m.Draw()
            d={name:m.GetDrawableVertices(i) for i,name in enumerate(ids)}
            if not all(math.isfinite(x) for v in d.values() for x in v):raise ValueError('nonfinite vertices')
            return d
        def delta(a,b):
            return {k:max((abs(x-y) for x,y in zip(a[k],b[k])),default=0) for k in a}
        rest=sample();result={};fixed=[];errors=[]
        for p in params:
            lo=sample(p,m.GetParamMinById(p));hi=sample(p,m.GetParamMaxById(p))
            a,b=delta(rest,lo),delta(rest,hi)
            moved={k for k in ids if max(a[k],b[k])>1e-6}
            if not moved:fixed.append(p)
            rule=targets.get(p,{})
            if not set(rule.get('move',[]))<=moved:errors.append(p+' expected motion absent')
            for k in rule.get('fixed',[]):
                if k not in ids or k in moved:errors.append(p+' check isolation of '+k)
            if rule.get('axis'):
                dim={'x':0,'y':1}[rule['axis']]
                for k in rule['move']:
                    if k not in hi:continue
                    d=sum(hi[k][dim::2])-sum(lo[k][dim::2])
                    if d*rule.get('sign',1)<=1e-6:errors.append(p+' direction '+k)
            result[p]=sorted(moved)
        residual=max(delta(rest,sample()).values())
        if residual>1e-5:errors.append('reset drift')
        print(json.dumps(dict(vertex_motion=result,inspect_opacity_or_inactive=fixed,reset_error=residual,failed=errors),indent=2),flush=True)
        return 1 if errors else 0
    finally:
        if 'm' in locals():del m
        live2d.dispose();glfw.destroy_window(win);glfw.terminate()
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('manifest',type=Path);ap.add_argument('--map',type=Path)
    o=ap.parse_args()
    sys.exit(run(o.manifest.resolve(),json.loads(o.map.read_text(encoding='utf-8-sig')) if o.map else {}))
