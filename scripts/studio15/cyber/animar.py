from pathlib import Path
import subprocess as sp, sys, tempfile, time
import numpy as np
root=Path(__file__).resolve().parents[3]
img=root/'cenarios/servidores/Servidores_Cyber.png'
import argparse
cli=argparse.ArgumentParser()
cli.add_argument('sala',choices=['servidores','reunioes'])
g=cli.add_mutually_exclusive_group()
g.add_argument('--audio',type=Path)
g.add_argument('--texto')
args=cli.parse_args()
wav=args.audio or root/'audio/referencias/Cyber_Hybrid_V2.wav'
if args.texto:
    wav=Path(sp.check_output(['bash',str(root/'scripts/voz.sh'),'cyber',args.texto],text=True).strip().splitlines()[-1])
if not wav.is_file(): cli.error(f'Áudio ausente: {wav}')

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
out=Path(_os.environ['VOIDBR_INTER'])/'Cyber.mp4' if 'VOIDBR_INTER' in _os.environ else _nova(folder,'Cyber_'+args.sala.capitalize()+'_V6','.mp4')
ff=['ffmpeg','-nostdin','-v','error']
def raw(*args):
    return sp.check_output(ff+list(args)+['pipe:1'])
size=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',str(img)]).strip()
if size!=b'1672,941': sys.exit('Use a imagem original Servidores_Cyber.png de 1672 × 941.')
base=np.frombuffer(raw('-i',str(img),'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo'),np.uint8).reshape(941,1672,3).copy()
audio=np.frombuffer(raw('-i',str(wav),'-map','0:a:0','-ac','1','-ar','48000','-f','f32le'),'<f4')
if not audio.size: cli.error('Áudio vazio')
N=(audio.size+1999)//2000
print(N,'quadros a 24 fps')
rms=np.sqrt(np.mean(np.pad(audio,(0,N*2000-audio.size)).reshape(N,2000)**2,axis=1))
del audio
level=np.clip((rms/max(np.percentile(rms,95),.0001)-.035)*1.3,0,1)
levels=np.convolve(np.pad(level,2),[.08,.22,.4,.22,.08],'valid')
Y,X=np.mgrid[200:384,640:1040]
glow=sum(np.exp(-((X-x)**2+(Y-y)**2)/310) for x,y in [(774,264),(904,264),(677,258),(992,258)])
import ctypes as ct, math
from math import sin,exp
here=Path(__file__).resolve().parent
plate=root/'scripts/cyber_v6/reunioes.png' if args.sala=='reunioes' else root/'cenarios/servidores/Servidores_Fundo.png'
bg=np.frombuffer(raw('-i',str(plate),'-vf','scale=1672:941','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo'),np.uint8).reshape(base.shape)
with tempfile.TemporaryDirectory() as tmp:
    lib=Path(tmp)/'cyber.so'
    sp.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(here/'cyber.cpp'),'-o',str(lib)],check=True)
    draw=ct.CDLL(str(lib)).draw
    draw.argtypes=[ct.c_void_p]*2+[ct.c_float]*9
    draw.restype=None
def gestos(energia):
    # Um gesto por trecho acentuado, sem seguir sílaba por sílaba.
    tempo=np.arange(len(energia))/24
    def suave(s):
        x=np.arange(-32,33)/24
        w=np.exp(-.5*(x/s)**2)
        return np.convolve(np.pad(energia,32),w/w.sum(),'valid')
    destaque=.65*suave(.11)+.35*suave(.24)
    picos=[]
    for j in np.argsort(-destaque):
        if destaque[j]<.17: break
        if j<4 or j>len(tempo)-7: continue
        if destaque[j]<max(destaque[j-3:j+4]): continue
        if all(abs(j-m)>32 for m in picos): picos.append(j)
    ang=np.zeros((2,len(tempo)))
    for n,j in enumerate(sorted(picos)):
        lado=(0,1,0,1,1,0)[n%6]
        for l in (0,1):
            principal=l==lado
            t=tempo-tempo[j]-(0 if principal else .115)
            amplitude=(.13+.21*destaque[j])*(1,.78,.92,.86)[n%4]
            largura=np.where(t<0,.23,.39) * (1 if principal else 1.12)
            ang[l]+=amplitude*(1 if principal else .19)*np.exp(-.5*(t/largura)**2)
    ang*=np.sin(np.clip(np.minimum(tempo,tempo[-1]-tempo)/.42,0,1)*np.pi/2)**2
    print('Ênfases (s)',tempo[sorted(picos)].round(2),'Pico por asa (graus)',np.degrees(ang.max(axis=1)).round(1))
    return ang,sorted(picos)
asas,picos=gestos(levels)
virada=np.zeros(N)
aceno=np.zeros(N)
pisca=np.zeros(N)
for n,j in enumerate(picos):
    sel=slice(max(0,j-30),j+42)
    x=(np.arange(N)[sel]-j)/24
    virada[sel]+=(.76,-.68,.45,-.85,.28)[n%5]*np.exp(-.5*((x-.18)/.44)**2)
    aceno[sel]+=np.exp(-((x-.06)/.18)**2)
rng=np.random.default_rng(42)
j=46
while j<N-4:
    j=j-6+int(np.argmin(levels[j-6:min(j+7,N-3)]))
    pisca[j-2:j+3]=[.3,.72,1,.67,.27]
    j+=int(rng.integers(64,109))

import json,os
intervals=json.loads(os.environ['DUO_TIMES'])
def pose(i,k,f):
    t=i/24
    def p(c,w): return exp(-((t-c)/w)**2)
    def hold(a,b,w): return .5*(math.tanh((t-a)/w)-math.tanh((t-b)/w))
    left,right=asas[:,i]
    att=max(hold(start-.25,end+.35,.23) for start,end in intervals)
    listen=max(hold(start-.7,end+.85,.34) for start,end in intervals)
    present=hold(intervals[0][0],intervals[-1][1],.32)
    turn=virada[i]*(1-.89*present)-1.48*att-.74*max(0,present-att)
    
    yaw=.158*turn+.012*sin(3*t)
    roll=.018*sin(2*t)-.069*turn
    nod=aceno[i]+sum(.8*p(end-.6,.19)+.45*p(start+1.5,.2) for start,end in intervals)
    pitch=.125*att+.10*nod-.04+.015*sin(3*t)+.019*k
    shift=21*turn+9*sin(2.5*t)
    lift=-6+4*sin(3.6*t)+5*nod
    out=bg.copy()
    draw(out.ctypes.data,f.ctypes.data,t,yaw,pitch,roll,shift,lift,left,right,6*turn+2*sin(4*t))
    return out

def frames():
    for i,k in enumerate(levels):
        f=base.copy()
        a=f[200:384,640:1040]
        a[:]=np.clip(a+glow[:,:,None]*k*[8,66,29],0,255)
        blink=pisca[i]
        if blink:
            for x in [774,904]:
                u=(X-x)/23
                v=(Y-264)/21
                d=u*u+v*v
                seam=.19-.19*u*u
                mask=np.clip((1.12-d)*6,0,1)*np.clip((abs(v-seam)-1.35*(1-blink))*10+1,0,1)
                val=22+21*np.exp(-((v+.48)**2+u*u)*3)-15*np.exp(-((v-seam)*17)**2)
                lid=val[:,:,None]+np.array([1,0,3])
                a[:]=a+(lid-a)*mask[:,:,None]
        if k>.01:
            # A mandíbula gira a partir dos cantos do bico.
            dx=X-838
            u=np.abs(dx)/52
            edge=np.sqrt(dx*dx+12)
            top=350-.81*edge-.0009*dx*dx
            h=Y-top
            w=np.clip(1-u**1.6,0,1)
            spread=24*k*w
            thick=8*w**.6
            z=(h-spread)/np.maximum(thick,.01)
            interior=np.array([43,8,5])+np.exp(-((h-15)/6)**2-(dx/16)**2)[:,:,None]*[95,27,15]
            shade=np.clip(.98-.74*z+.18*np.exp(-((dx+10)/9)**2),0,1)
            jaw=shade[:,:,None]*[242,134,12]+[11,4,1]
            jaw+=np.exp(-((z-.18)*9)**2)[:,:,None]*[36,65,38]
            rgb=np.where((z<0)[:,:,None],interior,jaw)
            mask=np.clip(np.minimum(h+1,spread+thick-h+.5),0,1)*np.clip(w*12,0,1)*min(1,k*8)
            a[:]=np.clip(a+(rgb-a)*mask[:,:,None],0,255)
        yield pose(i,k,f)
def render(hw):
    dev=['-vaapi_device','/dev/dri/renderD128'] if hw else []
    enc=['-c:v','h264_vaapi','-qp','21'] if hw else ['-c:v','libx264','-preset','veryfast','-crf','18']
    vf='scale=1920:1080:flags=lanczos,setsar=1,'+('format=nv12,hwupload' if hw else 'format=yuv420p')
    cmd=ff+['-y']+dev+['-f','rawvideo','-pix_fmt','rgb24','-s','1672x941','-r','24','-i','pipe:0','-i',str(wav),'-map','0:v','-map','1:a:0','-vf',vf]+enc+['-af','apad','-c:a','aac','-ar','48000','-b:a','192k','-t',str(N/24),'-movflags','+faststart',str(out)]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for frame in frames(): proc.stdin.write(frame)
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('Falha de codificação')
start=time.monotonic()
try:
    if not Path('/dev/dri/renderD128').exists(): raise RuntimeError('Sem dispositivo VAAPI')
    render(True)
    print('Codificação H.264 via VAAPI')
except (BrokenPipeError,RuntimeError) as err:
    print(err,'— usando CPU',flush=True)
    render(False)
print(out,round(time.monotonic()-start,1),'s de processamento',flush=True)
sp.run(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames,duration,sample_rate','-of','compact',str(out)],check=True)

# VoidBR exportações organizadas 1
