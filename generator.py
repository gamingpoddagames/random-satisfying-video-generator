#!/usr/bin/env python3
"""Dense marble crusher simulation: packed glossy marbles + twin geared paddles."""
import math, os, random, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

W,H,FPS=720,1280,24
CX,CY=360,635
ARENA=258
PALETTE=[(35,92,255),(245,38,82),(255,132,24),(44,210,72),(255,202,28),(22,194,220),(182,55,238),(255,75,164)]
BG=(3,4,8)

def gear(draw,x,y,rad,phase=0):
    pts=[]
    for i in range(48):
        a=2*math.pi*i/48+phase
        rr=rad if i%4 in (0,1) else rad*.88
        pts.append((x+math.cos(a)*rr,y+math.sin(a)*rr))
    draw.polygon(pts,fill=(38,43,52,255),outline=(190,199,211,255))
    draw.ellipse((x-rad*.72,y-rad*.72,x+rad*.72,y+rad*.72),fill=(83,94,108,255),outline=(220,226,233,255),width=3)
    draw.ellipse((x-rad*.43,y-rad*.43,x+rad*.43,y+rad*.43),fill=(28,33,42,255),outline=(155,168,182,255),width=4)
    for i in range(8):
        a=2*math.pi*i/8+phase
        px=x+math.cos(a)*rad*.57; py=y+math.sin(a)*rad*.57
        draw.ellipse((px-3,py-3,px+3,py+3),fill=(225,181,80,255))
    draw.ellipse((x-7,y-7,x+7,y+7),fill=(190,199,211,255))

def arms_at(t,phase):
    swing=.58*math.sin(t*1.25+phase)
    left=-swing
    right=math.pi+swing
    out=[]
    for px,py,a,side in [(CX-ARENA-34,CY,left,1),(CX+ARENA+34,CY,right,-1)]:
        length=ARENA+52
        ex=px+math.cos(a)*length; ey=py+math.sin(a)*length
        out.append((px,py,ex,ey,a))
    return out

def init_balls(seed,n=630):
    rng=random.Random(seed); pts=[]; spacing=15.0
    row=0; y=CY-ARENA+10
    while y<=CY+ARENA-10:
        x=CX-ARENA+10+(row%2)*spacing*.5
        while x<=CX+ARENA-10:
            if (x-CX)**2+(y-CY)**2 < (ARENA-10)**2:
                pts.append((x+rng.uniform(-1.2,1.2),y+rng.uniform(-1.2,1.2)))
            x+=spacing
        row+=1; y+=spacing*.866
    rng.shuffle(pts); pts=pts[:n]
    P=np.array(pts,dtype=np.float64)
    V=np.array([[rng.uniform(-18,18),rng.uniform(-18,18)] for _ in pts],dtype=np.float64)
    centers=[]
    for i in range(len(PALETTE)):
        a=2*math.pi*i/len(PALETTE)+rng.uniform(-.25,.25); rr=rng.uniform(80,160)
        centers.append((CX+math.cos(a)*rr,CY+math.sin(a)*rr))
    C=np.array([min(range(len(centers)),key=lambda j:(p[0]-centers[j][0])**2+(p[1]-centers[j][1])**2) for p in P])
    rng.shuffle(C)
    R=np.array([rng.uniform(6.0,7.5) for _ in pts])
    return P,V,R,C

def solve(P,V,R,dt,t,phase):
    arms=arms_at(t,phase); sub=dt/3
    for _ in range(3):
        P += V*sub
        cell=16.0; buckets={}
        for i,(x,y) in enumerate(P):
            buckets.setdefault((int(x//cell),int(y//cell)),[]).append(i)
        for (gx,gy),ids in buckets.items():
            cand=[]
            for ox in (-1,0,1):
                for oy in (-1,0,1): cand.extend(buckets.get((gx+ox,gy+oy),[]))
            for i in ids:
                for j in cand:
                    if j<=i: continue
                    dx=P[j,0]-P[i,0]; dy=P[j,1]-P[i,1]
                    md=R[i]+R[j]; d2=dx*dx+dy*dy
                    if d2<md*md and d2>1e-9:
                        d=math.sqrt(d2); nx=dx/d; ny=dy/d; overlap=md-d
                        P[i,0]-=nx*overlap*.51; P[i,1]-=ny*overlap*.51
                        P[j,0]+=nx*overlap*.51; P[j,1]+=ny*overlap*.51
                        rel=(V[j,0]-V[i,0])*nx+(V[j,1]-V[i,1])*ny
                        if rel<0:
                            impulse=-1.72*rel*.5
                            V[i,0]-=impulse*nx; V[i,1]-=impulse*ny
                            V[j,0]+=impulse*nx; V[j,1]+=impulse*ny
        D=P-np.array([CX,CY]); dist=np.linalg.norm(D,axis=1); lim=ARENA-R-3
        mask=dist>lim
        if np.any(mask):
            normals=D[mask]/dist[mask,None]; P[mask]=np.array([CX,CY])+normals*lim[mask,None]
            vn=np.sum(V[mask]*normals,axis=1); hit=vn>0
            vv=V[mask]; vv[hit]-=1.82*vn[hit,None]*normals[hit]; V[mask]=vv
        for px,py,ex,ey,a in arms:
            ax,ay=ex-px,ey-py; den=ax*ax+ay*ay
            rel=P-np.array([px,py]); u=np.clip((rel[:,0]*ax+rel[:,1]*ay)/den,0,1)
            q=np.array([px,py])+u[:,None]*np.array([ax,ay]); delta=P-q
            dd=np.linalg.norm(delta,axis=1); minimum=R+13; hit=dd<minimum
            if np.any(hit):
                norm=delta[hit]/np.maximum(dd[hit,None],1e-6)
                P[hit]=q[hit]+norm*minimum[hit,None]
                vn=np.sum(V[hit]*norm,axis=1); inward=vn<0
                vv=V[hit]; vv[inward]-=1.7*vn[inward,None]*norm[inward]
                vv += np.array([-math.sin(a),math.cos(a)])*24*sub
                V[hit]=vv
        V*=.999

def render(t,P,R,C,phase):
    im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im,'RGBA')
    for rad,alpha in [(ARENA+15,18),(ARENA+8,30)]:
        d.ellipse((CX-rad,CY-rad,CX+rad,CY+rad),outline=(110,145,190,alpha),width=8)
    d.ellipse((CX-ARENA,CY-ARENA,CX+ARENA,CY+ARENA),fill=(9,11,17,255),outline=(230,235,245,255),width=4)
    d.ellipse((CX-ARENA+5,CY-ARENA+5,CX+ARENA-5,CY+ARENA-5),outline=(105,115,135,100),width=1)
    for i in np.argsort(P[:,1]):
        x,y=P[i]; r=R[i]; col=PALETTE[int(C[i])]
        d.ellipse((x-r+2,y-r+3,x+r+2,y+r+3),fill=(0,0,0,145))
        d.ellipse((x-r,y-r,x+r,y+r),fill=col+(255,),outline=tuple(min(255,int(v*1.35+25)) for v in col)+(255,),width=1)
        d.ellipse((x-r*.55,y-r*.62,x-r*.05,y-r*.12),fill=(255,255,255,185))
        d.ellipse((x-r*.18,y+r*.28,x+r*.40,y+r*.70),fill=tuple(int(v*.55) for v in col)+(180,))
    for side,(px,py,ex,ey,a) in enumerate(arms_at(t,phase)):
        d.line((px,py,ex,ey),fill=(8,9,13,255),width=34)
        d.line((px,py,ex,ey),fill=(89,98,111,255),width=25)
        d.line((px,py,ex,ey),fill=(190,199,210,255),width=4)
        d.ellipse((ex-18,ey-18,ex+18,ey+18),fill=(55,63,75,255),outline=(225,230,237,255),width=3)
        gear(d,px,py,24,t*.8+side*.4)
    return im

def make_audio(path,duration,seed):
    sr=44100; n=int(sr*duration); t=np.arange(n)/sr
    rng=np.random.default_rng(seed)
    motor=np.sin(2*np.pi*(48+5*np.sin(2*np.pi*.18*t))*t)*.075+np.sin(2*np.pi*96*t)*.025
    audio=motor+rng.normal(0,.012,n); clicks=np.zeros(n)
    for sec in np.arange(.15,duration,.42):
        idx=int(sec*sr); length=min(900,n-idx)
        if length>0: clicks[idx:idx+length]+=np.sin(2*np.pi*950*np.arange(length)/sr)*np.exp(-np.arange(length)/150)*.11
    audio=np.clip(audio+clicks,-.8,.8)
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((audio*32767).astype('<i2').tobytes())

def make_video(index,duration,outdir):
    seed=random.randrange(1,2**31); rng=random.Random(seed); phase=rng.random()*math.tau
    P,V,R,C=init_balls(seed,rng.randint(590,660)); outdir.mkdir(parents=True,exist_ok=True)
    silent=outdir/f'.temp_{index}.mp4'; wav=outdir/f'.audio_{index}.wav'
    final=outdir/f'marble_crusher_{index:02d}_{seed}.mp4'
    cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(silent)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE); dt=1/FPS
    try:
        for frame in range(int(duration*FPS)):
            t=frame*dt; solve(P,V,R,dt,t,phase)
            proc.stdin.write(np.asarray(render(t,P,R,C,phase),dtype=np.uint8).tobytes())
        proc.stdin.close(); code=proc.wait()
        if code: raise RuntimeError(f'FFmpeg video encode failed: {code}')
    except Exception:
        proc.kill(); raise
    make_audio(wav,duration,seed)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(silent),'-i',str(wav),'-c:v','copy','-c:a','aac','-b:a','128k','-shortest','-movflags','+faststart',str(final)],check=True)
    silent.unlink(missing_ok=True); wav.unlink(missing_ok=True)
    print(f'Created {final} with {len(P)} marbles, seed={seed}')

def main():
    count=max(1,min(10,int(os.getenv('VIDEO_COUNT','3'))))
    duration=max(8,min(30,int(os.getenv('VIDEO_DURATION','20'))))
    for i in range(1,count+1): make_video(i,duration,Path('output'))

if __name__=='__main__': main()
