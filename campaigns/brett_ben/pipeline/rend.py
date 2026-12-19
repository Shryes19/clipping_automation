import json,sys,os
sys.path.insert(0,'/home/user/repo/campaigns/brett_ben/pipeline')
import render
clips=json.load(open(sys.argv[1])); only=sys.argv[2:]
for c in clips:
    if only and c['id'] not in only: continue
    vod=c.get('vod','2956440158')
    W=[w for s in json.load(open(f'/home/user/work/b7/w_{vod}.json')) for w in s['words']]
    o=c['off']; nw=[dict(w,s=w['s']-o,e=w['e']-o) for w in W if c['start']-2<w['s']-o<c['end']+2]
    cl=dict(c,layout=c.get('layout','brett_fn'),overlay='/home/user/repo/campaigns/brett_ben/assets/brett_banner_620.png',overlay_y=1680)
    out=f"/home/user/work/b7/out/{c['id']}.mp4"
    render.render(f"/home/user/work/b7/seg/{c['seg']}.mp4",nw,cl,out,c['tool'])
    open(out.replace('.mp4','.txt'),'w').write(c['caption'].strip()+'\n'); print('done',c['id'],flush=True)
