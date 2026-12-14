import sys,subprocess,os,re
V,S,E,O=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
os.chdir('/home/user/work/b7')
PL=f'pl_{V}.m3u8'
if not os.path.exists(PL) or os.path.getsize(PL)==0:
    U=subprocess.check_output(['yt-dlp','-g','-f','1080p60',f'https://www.twitch.tv/videos/{V}'],text=True).strip()
    open(f'base_{V}.txt','w').write(U.rsplit('/',1)[0]); open(PL,'w').write(subprocess.check_output(['curl','-s',U],text=True))
B=open(f'base_{V}.txt').read().strip()
lines=open(PL).read().splitlines()
ml=[l for l in lines if 'EXT-X-MAP' in l]
mp=re.search(r'URI="([^"]+)"',ml[0]).group(1) if ml else None
segs=[];t=0;d=None
for l in lines:
    if l.startswith('#EXTINF:'): d=float(l[8:].split(',')[0])
    elif l and not l.startswith('#'): segs.append((t,l)); t+=d
pick=[(st,n) for st,n in segs if st+12>=S and st<=E]
off=pick[0][0]
init=f'init_{V}.mp4'
if mp and not os.path.exists(init): subprocess.run(['curl','-s',f'{B}/{mp}','-o',init])
with open(f'seg/{O}.raw','wb') as f:
    if mp: f.write(open(init,'rb').read())
    for st,n in pick: f.write(subprocess.check_output(['curl','-s',f'{B}/{n}']))
subprocess.run(['ffmpeg','-v','error','-y','-i',f'seg/{O}.raw','-c','copy',f'seg/{O}.mp4']); os.remove(f'seg/{O}.raw')
print(O,'offset',round(off,3))
