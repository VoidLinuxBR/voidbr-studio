from pathlib import Path
import argparse,ctypes as C,subprocess as sp,tempfile,math
import numpy as np
root=Path(__file__).resolve().parents[3]
cli=argparse.ArgumentParser(description='Dica do Cyber em MOV transparente, 24 fps')
grp=cli.add_mutually_exclusive_group()
grp.add_argument('--texto')
grp.add_argument('--audio',type=Path)
cli.add_argument('--sem-transicao',action='store_true')
args=cli.parse_args()
img=root/'avatar/personagens/Sudo_Cyber.png'
wav=args.audio or root/'audio/referencias/Cyber_Robot_03.wav'
if args.texto:
    wav=Path(sp.check_output(['bash',str(root/'scripts/voz.sh'),'cyber',args.texto],text=True).strip().splitlines()[-1])
if not wav.is_file():cli.error(f'Falta {wav}')
ff=['ffmpeg','-nostdin','-v','error']
def raw(path,*opts):
    return sp.check_output(ff+['-i',str(path),*opts,'pipe:1'])
src=np.frombuffer(raw(img,'-frames:v','1','-pix_fmt','rgba','-f','rawvideo'),np.uint8).reshape(1254,1254,4)
audio=np.frombuffer(raw(wav,'-map','0:a:0','-ar','48000','-ac','1','-f','f32le'),'<f4')
if not audio.size:cli.error('Áudio vazio')
lead,tail=(0,0) if args.sem_transicao else (11,14)
frames=(len(audio)+1999)//2000
N=frames+lead+tail
audio=np.pad(audio,(lead*2000,(frames+tail)*2000-len(audio)))
rms=np.sqrt(np.mean(audio.reshape(N,2000)**2,axis=1))
v=np.clip((rms/max(.006,np.percentile(rms[lead:lead+frames],94))-.04)*1.18,0,1)**.65
import json,os
intervals=json.loads(os.environ['DUO_TIMES'])
def smooth(v,w):
    return np.convolve(np.pad(v,len(w)//2),w,'valid')/sum(w)
mouth=smooth(v,[1,5,2])
acc=smooth(v,np.hanning(13))
peaks=[]
for p in np.argsort(-acc):
    if acc[p]<.24:break
    if acc[p]>=max(acc[max(0,p-2):p+3]) and all(abs(p-j)>25 for j in peaks):peaks.append(p)
gesture=np.zeros((N,3))
for idx,p in enumerate(sorted(peaks)):
    window=slice(max(0,p-26),p+37)
    x=(np.arange(window.start,min(N,window.stop))-p)/24
    gesture[window,idx%2]+=np.exp(-.5*(x/np.where(x<0,.20,.33))**2)*acc[p]
    gesture[window,2]+=np.exp(-.5*((x-.05)/.13)**2)*acc[p]
blink=np.zeros(N)
rng=np.random.default_rng(11)
b=lead+31
while b<N-tail-4:
    b=b-5+int(np.argmin(acc[b-5:b+6]))
    blink[b-2:b+3]=[.29,.83,1,.68,.21]
    b+=int(rng.integers(51,89))

from datetime import datetime as _dt
import os as _os
def _nova(pasta,nome,ext):
    pasta.mkdir(parents=True,exist_ok=True)
    stamp=_dt.now().strftime('%Y-%m-%d_%H-%M-%S')
    for i in range(10000):
        destino=pasta/(nome+'_'+stamp+('' if not i else '_'+str(i))+ext)
        if not destino.exists():return destino
    raise RuntimeError('Sem nome disponível')
folder=root/'exportados/cyber'
folder.mkdir(parents=True,exist_ok=True)
out=Path(_os.environ['VOIDBR_INTER'])/'Cyber.mov' if 'VOIDBR_INTER' in _os.environ else _nova(folder,'Cyber_V3','.mov')
n=768
dst=np.empty((n,n,4),dtype=np.uint8)
def ease(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)
with tempfile.TemporaryDirectory() as tmp:
    lib=Path(tmp)/'cyber.so'
    sp.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(Path(__file__).with_name('cyber.cpp')),'-o',str(lib)],check=True)
    render=C.CDLL(str(lib)).render
    render.argtypes=[C.c_void_p,C.c_void_p,C.c_int]+[C.c_float]*12
    render.restype=None
    cmd=ff+['-f','rawvideo','-pix_fmt','rgba','-s',f'{n}x{n}','-r','24','-i','pipe:0','-i',str(wav),'-map','0:v','-map','1:a:0','-af',f'aresample=48000,adelay={lead*2000}S:all=1,apad,atrim=end_sample={N*2000}','-ac','1','-c:a','pcm_s16le','-c:v','qtrle','-pix_fmt','argb',str(out)]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for i in range(N):
            t=i/24
            a,b,nod=gesture[i]
            fade=1 if not lead else ease(i/9)*ease((N-i-1)/10)
            lean=a-b
            listening=1-max(.5*(math.tanh((t-x)/.24)-math.tanh((t-y)/.24)) for x,y in intervals)
            nod+=.8*sum(math.exp(-((t-y-.85)/.17)**2) for x,y in intervals)
            focus=.88+.12*listening+.055*math.sin(1.6*t)
            
            wave=math.sin(2.4*t)
            render(src.ctypes.data,dst.ctypes.data,n,1.19*(.89+.11*fade),24*(1-fade),fade,
                   -.132+.021*wave-.042*lean,56*focus+4*lean+2*wave,7*nod-18*focus,
                   blink[i],acc[i],mouth[i],-2.005+.022*a+.006*wave,1.62-.022*b-.006*wave,3*wave-2*nod)
            proc.stdin.write(dst)
        proc.stdin.close()
        if proc.wait():raise SystemExit('Falha na exportação')
print(out)

# VoidBR exportações organizadas 1
