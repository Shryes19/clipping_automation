import subprocess, sys, json
SRC='/home/user/work/dl/miv/official.mp4'
F='/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
clips=json.load(open(sys.argv[1])); out=sys.argv[2]; only=sys.argv[3:] 
def esc(t): return t.replace("\\","\\\\").replace(":","\\:").replace("'","\u2019").replace("%","\\%")
for c in clips:
    if only and c['id'] not in only: continue
    d=c['end']-c['start']
    if c['layout']=='crop':
        x=c.get('x',1312)
        v=f"[0:v]crop=1215:2160:{x}:0,scale=1080:1920,setsar=1[b]"
    else:
        z=c.get('zoom',1.35); w=int(1080*z)//2*2; h=int(w*9/16)//2*2
        v=(f"[0:v]split[a][f];[a]scale=480:854:force_original_aspect_ratio=increase,crop=480:854,boxblur=20:2,scale=1080:1920,eq=brightness=-0.12[bg];"
           f"[f]scale={w}:{h},crop=1080:{h}[fg];[bg][fg]overlay=0:(H-h)/2,setsar=1[b]")
    hook=c['hook'].split('|')
    dt=[]
    y0=330
    for i,l in enumerate(hook):
        dt.append(f"drawtext=fontfile={F}:text='{esc(l)}':fontsize=64:fontcolor=white:box=1:boxcolor=black@0.75:boxborderw=18:x=(w-text_w)/2:y={y0+i*104}:enable='lt(t,{c.get('hookdur',4)})'")
    dt.append(f"drawtext=fontfile={F}:text='MY ONLY VICE  -  OUT NOW':fontsize=44:fontcolor=white:box=1:boxcolor=0xE0218A@0.85:boxborderw=14:x=(w-text_w)/2:y=1560:enable='gte(t,{c.get('hookdur',4)})'")
    vf=v+";[b]"+",".join(dt)+f",fade=t=in:st=0:d=0.25,fade=t=out:st={d-0.4}:d=0.4[v]"
    cmd=['ffmpeg','-v','error','-y','-ss',str(c['start']),'-t',str(d),'-i',SRC,'-filter_complex',vf,'-map','[v]','-map','0:a',
         '-af',f"afade=t=in:st=0:d=0.2,afade=t=out:st={d-0.6}:d=0.6",'-c:v','libx264','-preset','medium','-crf','21','-r','30','-pix_fmt','yuv420p',
         '-c:a','aac','-b:a','160k','-movflags','+faststart',f"{out}/{c['id']}.mp4"]
    subprocess.run(cmd,check=True); open(f"{out}/{c['id']}.txt",'w').write(c['caption']); print('done',c['id'],flush=True)
