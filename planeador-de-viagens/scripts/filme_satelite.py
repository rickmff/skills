#!/usr/bin/env python3
"""
Filme vertical do roteiro visto de cima, com tempo e custo de cada percurso.
O formato do JSON e a origem das imagens estão em references/video.md.

    python3 scripts/filme_satelite.py filme.json mapas            junta as imagens de satélite
    python3 scripts/filme_satelite.py filme.json info             duração
    python3 scripts/filme_satelite.py filme.json prova p.png      imagens de cada percurso, para ver antes
    python3 scripts/filme_satelite.py filme.json filma saida.mp4  filme final, com música

Precisa de opencv-python, Pillow, numpy, ffmpeg, Playwright e da letra Inter (pasta em "letras").
"""
import cv2,numpy as np,math,sys,subprocess,json,pathlib,os,wave,concurrent.futures as cf
from PIL import Image,ImageDraw,ImageFont
if len(sys.argv)<3:sys.exit(__doc__)
CF=pathlib.Path(sys.argv[1]).resolve();C0=json.loads(CF.read_text(encoding='utf-8'));AQ=CF.parent;CMD=sys.argv[2]
LET=pathlib.Path(C0.get('letras','/usr/share/fonts/opentype/inter'))
if not (LET/'Inter-Medium.otf').is_file():sys.exit(f'ERRO: falta a letra Inter em {LET}. Põe a pasta certa em "letras".')
W,H,FPS=1080,1920,30
F=lambda n,s:ImageFont.truetype(str(LET/f'{n}.otf'),s)
R=6378137;mx=lambda l:l*math.pi/180*R;my=lambda l:R*math.log(math.tan(math.pi/4+l*math.pi/360))
MM=C0['mapas'];B={k:(m['oeste'],m['norte'],m['escala']) for k,m in MM.items()}
def junta():
    "cada mapa é uma grelha de imagens com o mesmo tamanho, da esquerda para a direita e de cima para baixo"
    for k,m in MM.items():
        lw,lh=m.get('mosaico',[1080,840]);c,fs=m['colunas'],m['imagens'];o=Image.new('L',(c*lw,-(-len(fs)//c)*lh))
        for i,f in enumerate(fs):o.paste(Image.open(AQ/f).convert('L').crop((0,0,lw,lh)),(i%c*lw,i//c*lh))
        a=np.asarray(o).astype(float);lo,hi=np.percentile(a,(1,99.5));a=(np.clip((a-lo)/(hi-lo),0,1)**1.15*150+8)*(1.45 if m.get('longe') else 1.3)
        a=np.clip(a,0,255);h,w=a.shape
        if not m.get('longe'):
            q=lambda n,d:np.clip(np.minimum(np.arange(n)+1,np.arange(n)[::-1]+1)/d,0,1)**.8;a*=np.outer(q(h,300 if w>1.6*h else 130),q(w,60))
        Image.fromarray(a.astype('uint8')).save(AQ/f'mapa_{k}.png');print('mapa',k,o.size)
if CMD=='mapas':junta();sys.exit()
MAP={}
for k in MM:
    MAP[k]=cv2.imread(str(AQ/f'mapa_{k}.png'),0)
    if MAP[k] is None:sys.exit('ERRO: corre primeiro o comando mapas')
LONGE={k for k,m in MM.items() if m.get('longe')};CRE={k:m['credito'] for k,m in MM.items()}
def P(m,lo,la): a,b,u=B[m];return((mx(lo)-mx(a))/u,(my(b)-my(la))/u)
def curva(p,n=24):
    p=np.asarray(p,float);q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]);o=[]
    for i in range(1,len(q)-2):
        for t in np.linspace(0,1,n,endpoint=False):
            a,b,c,d=q[i-1:i+3];o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[p[-1]])
def arco(a,b,k):
    a,b=np.array(a),np.array(b);t=np.linspace(0,1,160)[:,None];d=b-a;n=np.array([d[1],-d[0]]);c=(a+b)/2+n*k
    return (1-t)**2*a+2*t*(1-t)*c+t*t*b
D=C0['dias'];T=[]
for q in C0['percursos']:
    p=np.array([P(q['mapa'],*x) for x in q['pontos']],float);p=arco(p[0],p[-1],q.get('curva',.16)) if q['mapa'] in LONGE and len(p)==2 else curva(p,8 if len(p)<40 else 5)
    T.append((q['dia'],q['mapa'],p,q['icone'],q['titulo'],q['minutos'],q.get('exato',False),q['custo'],q.get('segundos',4),q['etiquetas'],q.get('a_pe',False),q.get('escala',1.1)))
ease=lambda t:t*t*t*(t*(6*t-15)+10)
clip=lambda x:max(0.,min(1.,x))
def spr(txt,f):
    b=f.getbbox(txt);im=Image.new('L',(b[2]+8,sum(f.getmetrics())+4));ImageDraw.Draw(im).text((2,2),txt,font=f,fill=255);return np.asarray(im)
C={}
def S(txt,n,s):
    if (txt,n,s) not in C:C[txt,n,s]=spr(txt,F(n,s)).astype(np.float32)/255
    return C[txt,n,s]
def cola(fr,a,x,y,op=1.,cor=255):
    x,y=int(round(x)),int(round(y));h,w=a.shape;x0,y0=max(x,0),max(y,0);x1,y1=min(x+w,W),min(y+h,H)
    if x1<=x0 or y1<=y0 or op<=0:return
    k=a[y0-y:y1-y,x0-x:x1-x]*op;r=fr[y0:y1,x0:x1];r[:]=r*(1-k)+cor*k
def icones():
    L=json.loads((pathlib.Path(__file__).resolve().parent.parent/'assets/lucide.json').read_text(encoding='utf-8'));o={};ns=sorted({t[3] for t in T});f=[AQ/f'icone_{n}.png' for n in ns]
    if not all(x.is_file() for x in f):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b=p.chromium.launch();pg=b.new_page(viewport={'width':96,'height':96})
            for n,x in zip(ns,f):pg.set_content(f'<body style="margin:0;background:#000"><svg width=96 height=96 viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{L[n]}</svg>');pg.screenshot(path=str(x))
            b.close()
    return {n:np.asarray(Image.open(x).convert('L').resize((64,64),Image.LANCZOS)).astype(np.float32)/255 for n,x in zip(ns,f)}
ICO=icones()
yy=np.arange(H,dtype=np.float32)
GR=1-(.86*np.clip((560-yy)/430,0,1)**1.2+.93*np.clip((yy-1180)/330,0,1)**.9)[:,None];GR=np.clip(GR,0,1)
class Leg:
    def __init__(s,t):
        s.d,s.m,p,s.ic,s.tit,s.min,s.certo,s.custo,s.seg,s.et,s.pe,s.esc=t
        L=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];s.L=L[-1];u=np.linspace(0,s.L,900);s.p=np.c_[np.interp(u,L,p[:,0]),np.interp(u,L,p[:,1])]
        a,b=s.p.min(0),s.p.max(0);w,h=np.maximum(b-a,1);s.fit=min(830/w,700/h,s.esc*1.35);s.c=(a+b)/2
        mh=MAP[s.m].shape;s.fit=max(s.fit,1080/mh[1]*1.0)
        mz=1180/mh[0]
        if s.m not in LONGE and s.fit<mz:
            s.fit=mz;e=s.p[-1];d=np.sign(s.p[0]-e);s.c=np.array([e[0]+d[0]*(540-150)/mz,s.c[1]])
        # câmara segue a ponta, suavizada
        k=np.ones(161)/161;q=np.pad(s.p,((80,80),(0,0)),'edge');s.sua=np.c_[np.convolve(q[:,0],k,'valid'),np.convolve(q[:,1],k,'valid')]
        s.ini=max(s.esc*1.25,s.fit*1.05)
    def cam(s,t):
        "t em 0..1 da perna: aproxima, segue, afasta"
        av=ease(clip((t-.10)/.68));i=av*899;f=ease(clip((t-.58)/.40))
        c=np.array([np.interp(i,np.arange(900),s.sua[:,j]) for j in(0,1)])*(1-f)+s.c*f
        z=math.exp(math.log(s.ini+(s.esc-s.ini)*ease(clip(t/.5)))*(1-f)+math.log(s.fit)*f)
        return c,z,av
BM=lambda m:cv2.BORDER_REFLECT_101 if m in LONGE else cv2.BORDER_CONSTANT
def limita(m,c,z):
    h,w=MAP[m].shape;hw=540/z;x=min(max(c[0],hw),w-hw) if w>2*hw else w/2
    top,bot=800/z,1120/z;y=c[1];y=min(max(y,top-(60 if w>1.6*h else 420)/z),h-bot+520/z);return np.array([x,y])
def fundo(m,c,z):
    M=np.float32([[z,0,540-z*c[0]],[0,z,820-z*c[1]]])
    src=MAP[m]
    if z<.75:src2=MAP.setdefault(m+'_2',cv2.resize(src,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA));M2=M.copy();M2[:,:2]*=2;return cv2.warpAffine(src2,M2,(W,H),flags=cv2.INTER_LINEAR,borderMode=BM(m))
    return cv2.warpAffine(src,M,(W,H),flags=cv2.INTER_CUBIC if z>1.05 else cv2.INTER_LINEAR,borderMode=BM(m))
eur=lambda v,ct:'Grátis' if ct==0 else (f'{v:.2f}'.replace('.',',') if ct%1 else f'{v:.0f}')+' €'
def dur(m,lim):
    m=int(round(m));return (f'{m//60} h {m%60:02d}' if m%60 or m<lim else f'{m//60} h') if lim>=60 and m>=60 else f'{m} min'
def quadro(leg,t,cam=None,hud=1.,dia=0.,rot=1.):
    c,z,av=leg.cam(t) if cam is None else cam
    c=limita(leg.m,c,z);fr=fundo(leg.m,c,z).astype(np.float32)
    s=(leg.p-c)*z+[540,820];n=max(2,int(av*899)+1)
    if rot>0:
        sh=16;q=lambda a:[(a*sh).astype(np.int32).reshape(-1,1,2)]
        lay=np.zeros((H,W),np.uint8);cv2.polylines(lay,q(s),False,255,5,cv2.LINE_AA,4);fr+= (255-fr)*(lay/255.*.32*rot)
        if av>0:
            g=np.zeros((H,W),np.uint8);cv2.polylines(g,q(s[:n]),False,255,26,cv2.LINE_AA,4)
            g2=cv2.resize(cv2.GaussianBlur(cv2.resize(g,(W//4,H//4)),(0,0),7),(W,H));fr*=1-.55*rot*(g/255.);fr+=(255-fr)*(g2/255.*.38*rot)
            l=np.zeros((H,W),np.uint8)
            if leg.pe:
                d=np.r_[0,np.cumsum(np.hypot(*np.diff(s[:n],axis=0).T))]
                for v in np.arange(0,d[-1],24):
                    x,y=np.interp(v,d,s[:n,0]),np.interp(v,d,s[:n,1]);cv2.circle(l,(int(x*sh),int(y*sh)),6*sh,255,-1,cv2.LINE_AA,4)
            else:cv2.polylines(l,q(s[:n]),False,255,11,cv2.LINE_AA,4)
            fr+=(255-fr)*(l/255.*rot)
    fr*=GR
    if rot>0:
        l=np.zeros((H,W),np.uint8);k=np.zeros((H,W),np.uint8)
        for i,(x,y) in((0,s[0]),(1,s[-1])):
            if leg.et[i] is None or not 290<y<1390:continue
            cv2.circle(k,(int(x*16),int(y*16)),17*16,255,-1,cv2.LINE_AA,4);cv2.circle(l,(int(x*16),int(y*16)),12*16,255,5,cv2.LINE_AA,4)
        fr*=1-k/255.*rot*.85;fr+=(255-fr)*(l/255.*rot)
        x,y=s[n-1] if av>0 else s[0];pu=(t*leg.seg*1.1)%1
        if 0<av<1:
            r=np.zeros((H,W),np.uint8);cv2.circle(r,(int(x*16),int(y*16)),int((20+46*pu)*16),255,-1,cv2.LINE_AA,4);fr+=(255-fr)*(r/255.*.28*(1-pu)*rot)
        h=np.zeros((H,W),np.uint8);cv2.circle(h,(int(x*16),int(y*16)),17*16,255,-1,cv2.LINE_AA,4);fr+=(255-fr)*(h/255.*rot)
        # etiquetas: por cima ou por baixo do ponto, sem se tocarem
        pos=[]
        for i,(px,py),op in((0,s[0],1),(1,s[-1],ease(clip((av-.75)/.25)))):
            if leg.et[i] is None or op<=0:continue
            op*=clip((px+30)/50)*clip((W+30-px)/50)*clip((py-240)/60)
            if op<=0:continue
            a=S(leg.et[i],'Inter-SemiBold',36);h_,w_=a.shape
            outro=s[-1] if i==0 else s[0];cima=py<=outro[1] if abs(py-outro[1])>30 else i==0
            bx=min(max(px-w_/2-18,30),W-w_-66);by=py-h_-52 if cima else py+34
            pill=np.zeros((h_+18,w_+36),np.uint8);r=(h_+18)//2;cv2.rectangle(pill,(r,0),(w_+36-r,h_+17),255,-1);cv2.circle(pill,(r,r),r-1,255,-1,cv2.LINE_AA);cv2.circle(pill,(w_+36-r,r),r-1,255,-1,cv2.LINE_AA)
            if by>1330 and py<1390:by=py-h_-52
            if by<300 and py>290:by=py+34
            if by<250 or by>1340:continue
            cola(fr,pill/255.,bx,by,op*rot*.94,255);cola(fr,a,bx+18,by+10,op*rot,16)
    if hud>0:
        d=D[leg.d]
        cola(fr,S(f'{d[0]} {d[1]}','Inter-SemiBold',44),70,132,hud*(1-dia));cola(fr,S(d[2],'Inter-Medium',38),70,190,hud*.62*(1-dia))
        e=ease(clip(t/.12));cola(fr,ICO[leg.ic],70,1440+(1-e)*24,hud*e);cola(fr,S(leg.tit,'Inter-SemiBold',46),156,1443+(1-e)*24,hud*e)
        op=hud*e;tm=dur(leg.min*av,leg.min) if av<1 else dur(leg.min,leg.min);cu=eur(leg.custo*av,leg.custo)
        cola(fr,S(tm,'InterDisplay-Bold',98),66,1560,op);cola(fr,S(cu,'InterDisplay-Bold',98),590,1560,op)
        cola(fr,S('Tempo' if leg.certo else 'Tempo aproximado','Inter-Medium',32),70,1532,op*.6);cola(fr,S('Para os dois','Inter-Medium',32),594,1532,op*.6)
        fr[1716:1722,70:1010]+=(255-fr[1716:1722,70:1010])*.22*op;x=int(70+940*av);fr[1716:1722,70:x]+=(255-fr[1716:1722,70:x])*op
        cola(fr,S('Imagens: '+CRE[leg.m],'Inter-Regular',24),70,1764,op*.5)
    if dia>0:
        fr*=1-.62*dia;d=D[leg.d];o=(1-dia)*36
        for txt,f,y,k in((d[1],'InterDisplay-Bold',330,560),(d[0],'InterDisplay-Bold',92,900),(d[2],'Inter-Medium',50,1024),(d[3],'Inter-Medium',42,1100)):
            a=S(txt,f,y);cola(fr,a,(W-a.shape[1])/2,k+o,dia*(.7 if k>1000 else 1))
    return fr
def titulo(fr,linhas,op):
    fr*=1-.5*op
    for txt,f,s,y,k in linhas:
        while S(txt,f,s).shape[1]>960:s-=4
        a=S(txt,f,s);cola(fr,a,(W-a.shape[1])/2,y+(1-op)*30,op*k)
LEG=[Leg(t) for t in T]
def plano():
    "devolve funções, uma por quadro"
    out=[];N=lambda s:int(round(s*FPS*.82));tr=.9;prev=None
    l0=LEG[0]
    for i in range(N(3)):
        t=i/N(3);out.append(('abre',t))
    for k,l in enumerate(LEG):
        novo=k==0 or LEG[k-1].d!=l.d;mesmo=k>0 and LEG[k-1].m==l.m
        n=N(.9 if not novo else 2.0)
        for i in range(n):out.append(('passa',k,(i+1)/n,novo,mesmo))
        for i in range(N(l.seg)):out.append(('perna',k,(i+1)/N(l.seg)))
        for i in range(N(.55)):out.append(('perna',k,1.))
    for i in range(N(4.2)):out.append(('fim',(i+1)/N(4.2)))
    return out
def fazer(q):
    if q[0]=='abre':
        l=LEG[0];c,z,_=l.cam(0);a=ease(q[1]);z0=l.fit*1.0;fr=quadro(l,0,(l.c*(1-a)+c*a*0+l.c*a*1,z0*(1+.06*q[1]),0),hud=0,rot=0)
        op=ease(clip(q[1]/.22))*(1-ease(clip((q[1]-.84)/.16)));A0=C0['abertura'];titulo(fr,[(A0[0],'InterDisplay-Bold',138,760,1),*[(x,'Inter-Medium',48,940+64*i,.75) for i,x in enumerate(A0[1:])]],op);fr*=ease(clip(q[1]/.12));return fr
    if q[0]=='perna':return quadro(LEG[q[1]],q[2])
    if q[0]=='passa':
        _,k,t,novo,mesmo=q;l=LEG[k];c1,z1,_=l.cam(0);e=ease(t)
        if novo:dia=ease(clip(t/.22))*(1-ease(clip((t-.80)/.20)))
        else:dia=0
        hud=ease(clip((t-.75)/.25))if novo or not mesmo else 1
        if k==0:
            c0,z0=l.c,l.fit*1.06;return quadro(l,0,(c0*(1-e)+c1*e,math.exp(math.log(z0)*(1-e)+math.log(z1)*e),0),hud=hud,dia=dia,rot=ease(clip((t-.7)/.3)))
        p=LEG[k-1];c0,z0,_=p.cam(1)
        if mesmo:
            zm=min(z0,z1)*.94;zz=math.exp((1-e)*math.log(z0)+e*math.log(z1)-math.sin(math.pi*e)*math.log(max(1,(z0*z1)**.5/zm))*.6)
            c=limita(p.m,c0,z0)*(1-e)+limita(l.m,c1,z1)*e
            a=clip(t/.4)
            if t<.4:return quadro(p,1,(c,zz,1),hud=(1-a),dia=dia,rot=1-a)
            return quadro(l,0,(c,zz,0),hud=ease(clip((t-(.8 if novo else .5))/.2)),dia=dia,rot=ease(clip((t-.6)/.4)))
        a=ease(clip((t-.15)/.5)) if not novo else ease(clip((t-.2)/.35))
        A=quadro(p,1,(c0,z0*(1+.35*e),1),hud=1-clip(t/.3),dia=dia,rot=1-clip(t/.4)) if a<1 else 0
        Bq=quadro(l,0,(c1,z1*(.72+.28*e),0),hud=hud,dia=dia,rot=ease(clip((t-.65)/.35))) if a>0 else 0
        return A*(1-a)+Bq*a
    t=q[1];l=LEG[-1];c0,z0,_=l.cam(1);op=ease(clip(t/.25));fr=quadro(l,1,(c0,z0*(1-.0*t),1),hud=1-clip(t/.15),rot=1-.6*op)
    Z=C0['fim'];titulo(fr,[(Z[0],'InterDisplay-Bold',118,720,1),(Z[1],'Inter-Medium',50,890,.75),(Z[2],'InterDisplay-Bold',150,1000,1),(Z[3],'Inter-Medium',46,1186,.75)],op);fr*=1-ease(clip((t-.88)/.12));return fr
rng=np.random.default_rng(3);G=[rng.normal(0,2.4,(H,W)).astype(np.float32) for _ in range(6)]
def musica(pl,dest):
    T=len(pl)/30;sr=44100;N=int((T+.5)*sr);L=np.zeros(N);R=np.zeros(N);rng=np.random.default_rng(4)
    def nota(t,m,v=.2,d=4,pan=0):
        i=int(t*sr);n=min(int(d*sr),N-i)
        if n<=0:return
        x=np.arange(n)/sr;fr=440*2**((m-69)/12);y=sum(a*np.sin(2*np.pi*fr*k*(1+.0004*k*k)*x)*np.exp(-x*(1.1+.7*k)) for k,a in((1,1),(2,.42),(3,.16),(4,.09),(5,.04)))
        y+=.05*rng.normal(size=n)*np.exp(-x*90);y*=np.minimum(x/.006,1)*np.minimum((n-np.arange(n))/2000,1)*v
        L[i:i+n]+=y*(1-pan*.5);R[i:i+n]+=y*(1+pan*.5)
    def base(t,d,ms,v=.05):
        i=int(t*sr);n=min(int((d+2)*sr),N-i);x=np.arange(n)/sr;e=np.minimum(x/1.6,1)*np.clip((d+2-x)/2,0,1)
        for m in ms:
            fr=440*2**((m-69)/12)
            for dt,ch in((.9985,L),(1.0015,R)): ch[i:i+n]+=v*e*(np.sin(2*np.pi*fr*dt*x)+.3*np.sin(4*np.pi*fr*dt*x)*(.6+.4*np.sin(.9*x)))
    AC=[(45,[57,60,64,67,71]),(41,[57,60,64,65,72]),(48,[55,60,64,67,74]),(43,[55,59,62,67,74])]
    b=60/84;c=8*b/2;t=0;k=0
    while t<T-3:
        bx,ns=AC[k%4];base(t,c,[bx,*ns[:3]],.03);nota(t,bx-12,.2,6)
        if t>2.4:
            for j in range(8):
                if rng.random()<.86:nota(t+j*b/2+rng.normal(0,.006),ns[(j*2+k)%5]+(12 if j in(3,6) else 0),.085+.05*(j%4==0),3.2,.5*np.sin(j+k))
        t+=c;k+=1
    # um toque a cada chegada e um acorde a cada dia novo
    for i in range(1,len(pl)):
        q=pl[i];p=pl[i-1]
        if q[0]=='perna' and q[2]>=1 and p[0]=='perna' and p[2]<1:nota(i/30,79,.10,3,.3);nota(i/30+.09,84,.08,3,-.3)
        if q[0]=='passa' and q[3] and p[:2]!=q[:2]:
            for m in(33,45,52):nota(i/30+.1,m,.16,6)
    for m in(45,57,64,69,72,76):nota(T-4.0,m,.13,5)
    S=np.stack([L,R])
    # sala simples
    for d,g in((.031,.3),(.047,.26),(.083,.2),(.131,.16),(.211,.12),(.337,.08)):
        n=int(d*sr);E=np.zeros_like(S);E[:,n:]=S[::-1,:-n]*g;S=S+E
    S=S[:,:int(T*sr)];x=np.arange(S.shape[1])/sr;S*=np.minimum(x/1.2,1)*np.clip((T-x)/2.2,0,1);S=np.tanh(S/np.abs(S).max()*1.5)*.72
    w=wave.open(str(dest),'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((S.T*32767).astype('<i2').tobytes())
def parte(a):
    i,j,f=a;pl=plano();cv2.setNumThreads(1);tmp=str(f)[:-4]+'_tmp.mp4'
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-b:v','5M','-maxrate','8M','-bufsize','10M','-preset','veryfast','-pix_fmt','yuv420p','-g','60',tmp],stdin=subprocess.PIPE)
    for k in range(i,j):p.stdin.write(np.clip(fazer(pl[k])+G[k%6]*.5,0,255).astype(np.uint8).tobytes())
    p.stdin.close()
    if p.wait():raise SystemExit('ERRO: o ffmpeg falhou')
    os.rename(tmp,f);return f
if __name__=='__main__':
    pl=plano();print(f'{len(LEG)} percursos, {len(pl)/FPS:.0f} segundos')
    if CMD=='prova':
        ks=[60]
        for k in range(len(LEG)):
            i=[j for j,q in enumerate(pl) if q[0]=='perna' and q[1]==k];ks+=[i[int(len(i)*.45)],i[-1]]
        ks.append(len(pl)-50);o=[cv2.resize(np.clip(fazer(pl[k]),0,255).astype(np.uint8),(300,533),interpolation=cv2.INTER_AREA) for k in ks];n=8;o+=[o[0]*0]*(-len(o)%n)
        cv2.imwrite(sys.argv[3],np.vstack([np.hstack(o[i:i+n]) for i in range(0,len(o),n)]));print('prova em',sys.argv[3])
    if CMD=='filma':
        c=max(1,min(8,os.cpu_count() or 1));q=np.linspace(0,len(pl),c+1).astype(int);fs=[AQ/f'parte_{i}.mp4' for i in range(c)]
        with cf.ProcessPoolExecutor(c) as ex:list(ex.map(parte,[(int(q[i]),int(q[i+1]),fs[i]) for i in range(c)]))
        l=AQ/'partes.txt';l.write_text(''.join(f"file '{f}'\n" for f in fs));musica(pl,AQ/'musica.wav')
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',l,'-i',AQ/'musica.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',sys.argv[3]],check=True);print('filme em',sys.argv[3])
