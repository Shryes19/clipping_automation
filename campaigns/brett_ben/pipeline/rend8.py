import json,sys
sys.path.insert(0,'/home/user/clipping_automation/campaigns/brett_ben/pipeline')
import render
clips=json.load(open(sys.argv[1])); only=sys.argv[2:]
offs={l.split()[0]:float(l.split()[2]) for l in open('/home/user/work/b8/offsets.txt')}
for c in clips:
    if only and c['id'] not in only: continue
    vod=c['vod']; o=offs[c['seg']]
    W=[w for s in json.load(open(f'/home/user/work/b8/w_{vod}.json')) for w in s['words']]
    nw=[dict(w,s=w['s']-o,e=w['e']-o) for w in W if c['vs']-2<w['s']<c['ve']+2]
    cl=dict(c,start=round(c['vs']-o,2),end=round(c['ve']-o,2),layout='brett_fn',overlay='/home/user/clipping_automation/campaigns/brett_ben/assets/brett_banner_620.png',overlay_y=1680)
    out=f"/home/user/work/b8/out/{c['id']}.mp4"
    render.render(f"/home/user/work/b8/seg/{c['seg']}.mp4",nw,cl,out,c['tool'])
    open(out.replace('.mp4','.txt'),'w').write(c['caption'].strip()+'\n'); print('done',c['id'],flush=True)
