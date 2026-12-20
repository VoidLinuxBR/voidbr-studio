import json,os,subprocess as sp,sys,datetime,tempfile,wave,hashlib
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parent
root=Path(__file__).resolve().parents[2]
ff=['ffmpeg','-nostdin','-v','error','-y']
def wav(p,x):
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,48000,0,'NONE',''));f.writeframes(x.astype('<i2').tobytes())
def audio(p):
    # Medição R128 antes do ganho constante, sem mudar o ritmo.
    import re,math
    cmd=ff+['-i',p,'-map','0:a:0','-ac','1','-ar','48000']
    buf=sp.check_output(cmd+['-f','s16le','-'])
    if not buf:return np.array([],dtype='<i2')
    inp=['ffmpeg','-nostdin','-hide_banner','-nostats','-f','s16le','-ar','48000','-ac','1','-i','pipe:0']
    report=sp.run(inp+['-af','loudnorm=I=-18:TP=-2:LRA=9:print_format=json','-f','null','-'],input=buf,stderr=sp.PIPE,check=True).stderr.decode(errors='replace')
    stats=json.loads(report[report.rindex('{'):report.rindex('}')+1])
    loud=float(stats['input_i'])
    if not math.isfinite(loud):
        if not any(buf):raise ValueError('Fala silenciosa')
        return np.frombuffer(buf,'<i2')
    gain=min(18,-18-loud)
    print(f'{p.name}  {loud:.1f} LUFS  ganho {gain:+.1f} dB',flush=True)
    y=sp.check_output(inp+['-v','error','-af',f'volume={gain}dB,alimiter=limit=0.77:level=false:latency=1','-f','s16le','-'],input=buf)
    return np.frombuffer(y,'<i2')[:len(buf)//2]
def animate(w,h,g,times,room='servidores'):
    first,last=times[0][0],times[-1][1]
    wav(w/'host.wav',h)
    wav(w/'guest.wav',g[(first+11)*2000:(last-14)*2000])
    procs=[]
    for actor,sound,offset in [('core','guest',first),('cyber','host',0)]:
        cues=json.dumps([[(s-offset)/24,(e-offset)/24] for s,e in times])
        cmd=[sys.executable,base/actor/'animar.py']+([room] if actor=='cyber' else [])+['--audio',w/(sound+'.wav')]
        procs.append(sp.Popen(cmd,env=dict(os.environ,VOIDBR_INTER=str(w),DUO_TIMES=cues)))
    if any([p.wait() for p in procs]):raise RuntimeError('Erro ao gerar personagens')
def render(inputs,filters,dest,audio_map):
    args=ff.copy()
    for path in inputs:args+=['-i',path]
    sp.check_call(args+['-filter_complex',';'.join(filters),'-map','[out]','-map',audio_map,'-c:a','aac','-b:a','192k','-ar','48000','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',dest])
def choose(title,paths):
    print(title)
    for i,p in enumerate(paths,1):print(i,p)
    value=input('Número ou caminho | 0 voltar > ').strip()
    if value in ('','0'):raise SystemExit
    if value.isdecimal() and 1<=int(value)<=len(paths):return paths[int(value)-1]
    p=Path(value.strip('"').strip("'")).expanduser()
    if not p.is_file():raise ValueError('Arquivo não encontrado')
    return p
def approved():
    return input('Enviar textos ao Edge-TTS? [s/N] > ').lower()=='s'
def script():
    folder=Path('roteiros/dupla')
    folder.mkdir(parents=True,exist_ok=True)
    if input('Enter selecionar diálogo | N criar > ').lower()!='n':
        return choose('Diálogos',sorted(folder.glob('*.txt')))
    name=input('Nome > ').strip().removesuffix('.txt')
    if not name or '/' in name or name.startswith('.'):raise ValueError('Nome inválido')
    rows=[]
    while True:
        a=input('C Cyber | R Core | S salvar | 0 cancelar > ').lower()
        if a=='0':raise SystemExit
        if a=='s':
            if {x.split('|')[0] for x in rows}!={'cyber','core'}:print('Inclua os dois personagens.');continue
            p=folder/(name+'.txt')
            with p.open('x') as f:f.write('\n'.join(rows)+'\n')
            return p
        if a not in ('c','r'):continue
        line=input('Texto > ').strip()
        if line:rows.append(('cyber' if a=='c' else 'core')+'|texto|'+line)
def dialogue(w):
    path=script()
    lines=[]
    for i,line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1):
        if not line.strip() or line.lstrip().startswith('#'):continue
        parts=[s.strip() for s in line.split('|',2)]
        if len(parts)!=3 or parts[0] not in ('cyber','core') or parts[1] not in ('texto','audio') or not parts[2]:raise ValueError(f'Linha {i} inválida')
        if parts[1]=='audio' and not Path(parts[2]).expanduser().is_file():raise ValueError(f'Áudio ausente na linha {i}')
        lines.append(parts)
        print(*parts)
    if len(set(a for a,k,s in lines))!=2:raise ValueError('Inclua Cyber e Core')
    room='reunioes' if input('Enter servidores | R reuniões > ').lower()=='r' else 'servidores'
    if any(k=='texto' for a,k,s in lines) and not approved():raise SystemExit
    data=[]
    pos=16
    times=[]
    for a,k,s in lines:
        if k=='texto':
            s=sp.check_output(['bash','scripts/voz.sh',a,s],text=True).strip().splitlines()[-1]
            print('Voz salva',s)
        x=audio(Path(s).expanduser().resolve())
        if not x.size:raise ValueError('Áudio vazio')
        end=pos+(len(x)+1999)//2000
        if a=='core':times.append((pos-11,end+14))
        data.append((a,pos*2000,x))
        pos=end+13
    h=np.zeros((pos+15)*2000,dtype='<i2')
    g=np.zeros_like(h)
    for a,i,x in data:(h if a=='cyber' else g)[i:i+len(x)]=x
    wav(w/'mix.wav',h+g)
    animate(w,h,g,times,room)
    fx=[f'[1:v]scale=540:540:flags=lanczos,format=rgba,settb=1/24,setpts=PTS-STARTPTS+{times[0][0]}[g]','[0:v][g]overlay=95:295:repeatlast=0:eof_action=pass[out]']
    render([w/'Cyber.mp4',w/'Core.mov',w/'mix.wav'],fx,w/'final.mp4','2:a')
def seconds(s):
    a=[float(n) for n in s.replace(',','.').split(':')]
    if not 1<=len(a)<=3 or any(n<0 for n in a) or any(n>=60 for n in a[1:]):raise ValueError('Tempo inválido')
    return sum(n*60**i for i,n in enumerate(reversed(a)))
def zoom(w):
    files=[p for d in ('capturas','projetos','exportados') for p in sorted(Path(d).rglob('*')) if p.suffix.lower() in ('.mp4','.mkv','.mov','.webm')]
    v=choose('Vídeo para ampliar',files).resolve()
    duration=float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',v]))
    print('Coordenadas em 1920 × 1080. A lupa mostra uma faixa de 860 × 64 pixels em tamanho duplo.')
    print('Exemplo para o terminal da aula 01. Versão em 90,460. Origem em 90,572.')
    marks=[]
    while True:
        s=input('Início mm:ss | Enter renderizar > ').strip()
        if not s:break
        t=seconds(s)
        e=seconds(input('Fim mm:ss > '))
        x=int(input('X à esquerda [90] > ') or 90)
        y=int(input('Y no topo da faixa > '))
        if not (0<=x<=1060 and 0<=y<=1016 and 0<=t<e<=duration and e-t>.5 and (not marks or t>=marks[-1][1])):
            print('Confira coordenadas, duração e ordem.');continue
        marks.append((t,e,x,y))
    if not marks:return
    def coord(j):
        expr='0'
        for m in marks:expr=f'if(between(t,{m[0]},{m[1]}),{m[j]},{expr})'
        return expr
    d='+'.join(f'clip(min((t-{t})*5,({e}-t)*5),0,1)' for t,e,x,y in marks)
    fx=['[0:v]setpts=PTS-STARTPTS,fps=24,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,split=2[main][src]',f"[src]crop=860:64:x='{coord(2)}':y='{coord(3)}',scale=1720:128:flags=lanczos,drawbox=x=0:y=0:w=iw:h=ih:color=0x55eab3:t=3[lens]",f"[main][lens]overlay=x=100:y='H-202*({d})'[out]"]
    render([v],fx,w/'final.mp4','0:a:0?')
if __name__=='__main__':
    os.chdir(root)
    out=root/'exportados/episodios'
    out.mkdir(exist_ok=True,parents=True)
    duo=sys.argv[1]=='13'
    target=out/(('Dupla_' if duo else 'Lupa_')+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f.mp4'))
    try:
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            w=Path(tmp)
            (dialogue if duo else zoom)(w)
            if (w/'final.mp4').is_file():
                os.link(w/'final.mp4',target)
                print('Resultado',target)
    except (ValueError,OSError,sp.CalledProcessError,RuntimeError) as exc:print('Montagem interrompida',exc)
