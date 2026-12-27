"""Draws the inside of a slotted aluminium profile so that its area and second moments are its maker's.

The makers publish the outside, the slot's opening and the values of the section, not the rooms inside.
fit() looks for them: the lips and the room of the slots, the closed rooms between two slots, the rooms in
the corners. Needs numpy and scipy. Lengths in mm; areas in cm2 and second moments in cm4, as catalogues have them.
"""
import math, sys, json
import numpy as np
from scipy.optimize import minimize, differential_evolution
def poly(p):
    p=np.asarray(p,float); x,y=p[:,0],p[:,1]; x1,y1=np.roll(x,-1),np.roll(y,-1); c=x*y1-x1*y
    return c.sum()/2,((y*y+y*y1+y1*y1)*c).sum()/12,((x*x+x*x1+x1*x1)*c).sum()/12,((x+x1)*c).sum()/6,((y+y1)*c).sum()/6
def shape(W,H,m,s,l,w,h,d,core,k,t,r=1.5,closed=(0,0,0,0),mouth=0,g=None,wi=None,kv=None):
    """outer loop and holes; closed = bottom, right, top, left"""
    nx,ny=round(W/m),round(H/m); b=max(s*0.6,w-2*(d-l-h)) if d>l+h else w
    cx=[-W/2+m*(i+.5) for i in range(nx)]; cy=[-H/2+m*(i+.5) for i in range(ny)]
    prof=[(-s/2,0),(-s/2,l),(-w/2,l),(-w/2,l+h),(-b/2,d),(b/2,d),(w/2,l+h),(w/2,l),(s/2,l),(s/2,0)]
    if mouth: prof=[(-mouth/2,0),(-s/2,min(l,(mouth-s)/2))]+prof[1:-1]+[(s/2,min(l,(mouth-s)/2)),(mouth/2,0)]
    cham=[(-w/2,l),(-w/2,l+h),(-b/2,d),(b/2,d),(w/2,l+h),(w/2,l)]
    out=[];holes=[]
    def side(n,centres,to,shut):
        for c in centres:
            if shut: holes.append([to(c+a,q) for a,q in cham])
            else: out.extend(to(c+a,q) for a,q in prof)
    c4=lambda x,y,sx,sy:[(x+sx*r*(1-math.cos(a)),y+sy*r*(1-math.sin(a))) for a in np.linspace(0,math.pi/2,5)]
    out+=c4(-W/2,-H/2,1,1); side(0,cx,lambda a,q:(a,-H/2+q),closed[0])
    out+=c4(W/2,-H/2,-1,1)[::-1]; side(1,cy,lambda a,q:(W/2-q,a),closed[1])
    out+=c4(W/2,H/2,-1,-1); side(2,cx[::-1],lambda a,q:(2*0+a,H/2-q),closed[2]) if False else None
    for c in cx[::-1]:
        if closed[2]: holes.append([(c+a,H/2-q) for a,q in cham])
        else: out.extend((c-a,H/2-q) for a,q in prof)
    out+=c4(-W/2,H/2,1,-1)[::-1]
    for c in cy[::-1]:
        if closed[3]: holes.append([(-W/2+q,c+a) for a,q in cham])
        else: out.extend((-W/2+q,c-a) for a,q in prof)
    n=24
    circ=[]
    for x in cx:
        for y in cy: circ.append((x,y,core/2))
    # between two cells: both slots' rooms, closed
    e=[(-w/2,0),(-w/2,d-(l+h)*0-0),]
    G=g or d; WI=wi or w; hb=max(core*.5+1,WI/2-(G-min(G,l+h))) if g else b/2
    half=[(-WI/2,0),(-WI/2,min(G,l+h)),(-hb,G),(hb,G),(WI/2,min(G,l+h)),(WI/2,0)]
    full=[(a,q) for a,q in half[1:5]]+[(-a,-q) for a,q in half[1:5]]
    for i in range(1,nx):
        for y in cy: holes.append([(-W/2+m*i+q,y+a) for a,q in full])
    for j in range(1,ny):
        for x in cx: holes.append([(x+a,-H/2+m*j+q) for a,q in full])
    KV=k+t if kv is None else kv
    if k>0.3 or KV>0.5:
        for i in range(nx+1):
            for j in range(ny+1):
                x,y=-W/2+m*i,-H/2+m*j
                x0,x1=((x+t,x+t+k) if i==0 else (x-t-k,x-t) if i==nx else (x-KV,x+KV) if 0<j<ny else (x-k,x+k)); y0,y1=((y+t,y+t+k) if j==0 else (y-t-k,y-t) if j==ny else (y-KV,y+KV) if 0<i<nx else (y-k,y+k))
                if min(x1-x0,y1-y0)>0.5: holes.append([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
    return out,holes,circ
def vals(o,hs,cs):
    A,Ix,Iy,_,_=poly(o); A,Ix,Iy=(abs(A),abs(Ix),abs(Iy))
    for q in hs:
        a,i,j,_,_=poly(q); A-=abs(a);Ix-=abs(i);Iy-=abs(j)
    for x,y,r in cs:
        a=math.pi*r*r;A-=a;Ix-=a*r*r/4+a*y*y;Iy-=a*r*r/4+a*x*x
    return A/100,Ix/1e4,Iy/1e4
# line: module, slot, core, lip, inner, depth (lo,hi)
L={"i5":(20,5.0,4.3,(1.6,2.2),(10.5,12),(6.0,6.6)),"i6":(30,6.2,5.5,(1.8,3.6),(14,17),(8.6,10)),"i8":(40,8.2,6.8,(4.4,4.6),(19.9,20.1),(12.2,12.5)),
"r6":(20,6,4.3,(1.3,2.2),(10,12),(5.8,6.6)),"r8":(30,8,6.8,(1.7,3),(15,17),(8.5,10)),"r40":(40,10,6.8,(2.5,5),(18,21),(11.5,14)),"r45":(45,10,10,(3,6),(18,21),(12.5,15)),"r50":(50,10,10,(3,6),(18,21),(12.5,15)),"r60":(60,10,10,(3,6),(18,21),(12.5,20)),
"m30":(30,6,5.0,(1.5,2.5),(11,14),(8,10)),"m45":(45,8.2,7.5,(2.2,5),(14,17),(12,14.5)),"v":(20,6.2,4.2,(1.6,2.0),(10.8,11.4),(5.9,6.5))}
def pd(P,Q):
    P=np.asarray(P);A=np.asarray(Q);B=np.roll(A,-1,0);D=B-A;t=np.clip(((P[:,None]-A)*D).sum(-1)/np.maximum((D*D).sum(-1),1e-12),0,1)
    return np.sqrt((((P[:,None]-(A+t[...,None]*D))**2).sum(-1)).min())
def gap(o,hs,cs):
    L=[o]+hs+[[(x+r*math.cos(a),y+r*math.sin(a)) for a in np.linspace(0,2*math.pi,16,endpoint=False)] for x,y,r in cs]
    bb=[(min(p[0] for p in q),min(p[1] for p in q),max(p[0] for p in q),max(p[1] for p in q)) for q in L]; g=9.
    for i in range(len(L)):
        for j in range(i):
            if j and (bb[i][0]>bb[j][2]+2 or bb[j][0]>bb[i][2]+2 or bb[i][1]>bb[j][3]+2 or bb[j][1]>bb[i][3]+2): continue
            g=min(g,pd(L[i],L[j]),pd(L[j],L[i]))
    return g
def inside(p,Q):
    x,y=p;c=False
    for i in range(len(Q)):
        x0,y0=Q[i-1];x1,y1=Q[i]
        if (y0>y)!=(y1>y) and x<(x1-x0)*(y-y0)/(y1-y0)+x0: c=not c
    return c
def sound(o,hs,cs):
    """every hole in the bar and none in another"""
    if any(not inside(p,o) for q in hs for p in q): return False
    return not any(inside(p,b) for a in range(len(hs)) for bq in range(len(hs)) if a!=bq for p in hs[a] for b in (hs[bq],))
def fit(line,W,H,A,Ix,Iy,closed=(0,0,0,0),mouth=0,seed=1):
    m,s,core,lb,wb,db=L[line]; many=W>m or H>m; deep=W>m and H>m; low=1.0 if m<=30 else 1.3
    def make(v):
        l,w,d,hf,kf,t=v[:6]; h=1+hf*(d-l-1.2); kmax=max(0,m/2-t-(w/2+t)); p=dict(W=W,H=H,m=m,s=s,l=l,w=w,h=h,d=d,core=core,k=kf*kmax,t=t,closed=closed,mouth=mouth)
        if many: p["g"]=d+v[6]*max(0,m/2-core/2-low-.5-d); p["wi"]=w*.5+v[7]*w*.75
        if deep: p["kv"]=v[8]*max(0,m/2-p["wi"]/2-low)
        return p
    def cost(v):
        p=make(v); q=shape(**p); a,i,j=vals(*q); e=0
        if A: e+=(4*(a/A-1))**2
        if Ix: e+=(i/Ix-1)**2
        if Iy: e+=(j/Iy-1)**2
        if e<.02:
            z=gap(*q)
            if z<low: e+=(low-z)**2*.05
            if not sound(*q): e+=1
        else: e+=.1
        return e
    B=[lb,wb,db,(0,1),(0,1),(low,4 if m<60 else 6)]+([(0,1)]*2 if many else [])+([(0,1)] if deep else [])
    r=differential_evolution(cost,B,seed=seed,maxiter=70,popsize=9,tol=1e-7)
    p=make(r.x); q=shape(**p); a,i,j=vals(*q); p["gap"]=gap(*q); p["ok"]=sound(*q); return p,(a,i,j)
