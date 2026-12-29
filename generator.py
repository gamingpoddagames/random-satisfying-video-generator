#!/usr/bin/env python3
"""Create original, randomized satisfying physics-style videos."""
import math, os, random, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS = 720, 1280, 24
CX, CY = W // 2, 630
RING_R = 275
PALETTE = ["#ff315a", "#ffb52e", "#20d6c7", "#8c65ff", "#f5f5f5", "#53a8ff", "#ff70c8", "#b7f34b"]

def mix(a, b, t):
    return a + (b-a)*t

def draw_frame(t, duration, balls, seed):
    im = Image.new("RGB", (W, H), (7, 8, 15))
    d = ImageDraw.Draw(im, "RGBA")
    # Subtle radial atmosphere
    for rr in range(480, 80, -24):
        alpha = int(2 + (480-rr)/16)
        d.ellipse((CX-rr, CY-rr, CX+rr, CY+rr), fill=(20, 26, 48, alpha))
    # Arena rings and outer glow
    for width, col in [(22,(20,220,220,20)),(10,(50,180,255,65)),(4,(110,225,255,190))]:
        d.ellipse((CX-RING_R, CY-RING_R, CX+RING_R, CY+RING_R), outline=col, width=width)
    d.ellipse((CX-RING_R+20,CY-RING_R+20,CX+RING_R-20,CY+RING_R-20), outline=(255,255,255,35), width=2)

    # Two rotating mechanical paddles, deliberately stylized but realistic-metal looking
    angle = t * 1.25
    for offset, length, width in [(angle, 225, 25), (angle+math.pi, 190, 19)]:
        ex = CX + math.cos(offset)*length
        ey = CY + math.sin(offset)*length
        d.line((CX,CY,ex,ey), fill=(0,0,0,210), width=width+12)
        d.line((CX,CY,ex,ey), fill=(105,120,145,255), width=width)
        d.line((CX,CY,ex,ey), fill=(220,230,245,230), width=4)
        d.ellipse((ex-width,ey-width,ex+width,ey+width), fill=(35,45,60,255), outline=(220,230,245,255), width=4)
        for k in range(4):
            px = mix(CX,ex,(k+1)/5); py=mix(CY,ey,(k+1)/5)
            d.ellipse((px-4,py-4,px+4,py+4), fill=(245,185,75,255))
    d.ellipse((CX-36,CY-36,CX+36,CY+36), fill=(35,42,55,255), outline=(235,240,250,255), width=5)
    d.ellipse((CX-10,CY-10,CX+10,CY+10), fill=(255,190,65,255))

    # Balls bounce inside the arena and collide with rotating arms
    for b in balls:
        x,y,vx,vy,rad,col = b
        # soft shadow and glossy sphere
        d.ellipse((x-rad+7,y-rad+12,x+rad+7,y+rad+12), fill=(0,0,0,95))
        d.ellipse((x-rad,y-rad,x+rad,y+rad), fill=col, outline=(255,255,255,210), width=3)
        d.ellipse((x-rad*.55,y-rad*.62,x-rad*.05,y-rad*.12), fill=(255,255,255,125))
    # Header and footer typography
    d.text((W//2,90), "SATISFYING MOTION", anchor="mm", fill=(225,235,255,225), stroke_width=1)
    d.text((W//2, H-105), "RANDOM • PHYSICS • LOOP", anchor="mm", fill=(135,155,190,190))
    return im

def simulate_frame(balls, dt, t):
    a=t*1.25
    arms=[(a,225,25),(a+math.pi,190,19)]
    for b in balls:
        x,y,vx,vy,r,col=b
        x+=vx*dt; y+=vy*dt
        dx=x-CX; dy=y-CY; dist=math.hypot(dx,dy) or 1
        limit=RING_R-r-12
        if dist>limit:
            nx,ny=dx/dist,dy/dist
            x=CX+nx*limit; y=CY+ny*limit
            dot=vx*nx+vy*ny
            if dot>0: vx-=1.85*dot*nx; vy-=1.85*dot*ny
        # Paddle segment collision
        for ang,length,width in arms:
            ux,uy=math.cos(ang),math.sin(ang)
            along=max(0,min(length,dx*ux+dy*uy))
            px,py=CX+along*ux,CY+along*uy
            qx,qy=x-px,y-py; q=math.hypot(qx,qy) or 1
            min_dist=r+width*.5
            if q<min_dist:
                nx,ny=qx/q,qy/q
                x=px+nx*min_dist; y=py+ny*min_dist
                dot=vx*nx+vy*ny
                if dot<0: vx-=1.8*dot*nx; vy-=1.8*dot*ny
                # tiny impulse from moving arm
                vx += -uy*2.2; vy += ux*2.2
        # Mild drag and gravity-free arcade motion
        vx*=0.999; vy*=0.999
        b[0],b[1],b[2],b[3]=x,y,vx,vy

def make_video(index, duration, outdir):
    seed=random.randrange(1,2**31); rng=random.Random(seed)
    balls=[]
    for i in range(rng.randint(8,13)):
        ang=rng.random()*math.tau; dist=rng.uniform(55,195)
        x=CX+math.cos(ang)*dist; y=CY+math.sin(ang)*dist
        speed=rng.uniform(100,260); direction=rng.random()*math.tau
        balls.append([x,y,math.cos(direction)*speed,math.sin(direction)*speed,
                      rng.randint(17,29), rng.choice(PALETTE)])
    frames=int(duration*FPS)
    outdir.mkdir(parents=True,exist_ok=True)
    path=outdir/f"satisfying_{index:02d}_{seed}.mp4"
    cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-vcodec","rawvideo",
         "-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
         "-an","-c:v","libx264","-preset","veryfast","-crf","19",
         "-pix_fmt","yuv420p","-movflags","+faststart",str(path)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    dt=1/FPS
    try:
        for frame in range(frames):
            t=frame*dt
            simulate_frame(balls,dt,t)
            arr=np.asarray(draw_frame(t,duration,balls,seed),dtype=np.uint8)
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        code=proc.wait()
        if code: raise RuntimeError(f"FFmpeg exited with code {code}")
    except Exception:
        proc.kill()
        raise
    print(f"Created {path} ({duration}s, seed={seed})")

def main():
    count=max(1,min(10,int(os.getenv("VIDEO_COUNT","5"))))
    duration=max(15,min(30,int(os.getenv("VIDEO_DURATION","20"))))
    out=Path("output")
    for i in range(1,count+1): make_video(i,duration,out)

if __name__=="__main__": main()
