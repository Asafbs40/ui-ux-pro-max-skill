"""How the v3 centreline was found: a closed 30 m curve with a fixed height profile, minimising curvature and
its rate under lane separation, table edges, the pit strip and a soft cost for driving under the deck.
Offline tool (needs numpy, scipy, autograd). Writes centreline_v3.json, which track_plan.py reads."""
import autograd.numpy as np, numpy as onp, math, sys, json
from autograd import value_and_grad
from scipy.optimize import minimize
from multiprocessing import Pool
BX,BY,L0=6000.,2500.,30075.; N=300; H=200.; EDGE=250.; SEP=385.
th=math.atan(.1); lt=1200*math.sin(th); ht=1200*(1-math.cos(th)); RL=2*lt+(H-2*ht)/.1
def up(d):
    d=onp.clip(d,0,RL); u=onp.minimum(d,RL-d)
    lo=onp.where(u<lt,1200-onp.sqrt(1200**2-onp.minimum(u,lt)**2),ht+(u-lt)*.1)
    return onp.where(d<RL/2,lo,H-lo)
def zf(s,Lf):   # lower [0,Lf], up, upper, down
    return onp.where(s<Lf+RL,up(s-Lf),H-up(s-(L0-RL)))
ss=onp.arange(N)*L0/N; Lf=(L0-2*RL)/2; Z=zf(ss,Lf)
ds=onp.abs(ss[:,None]-ss[None]); ds=onp.minimum(ds,L0-ds)
dz=onp.abs(Z[:,None]-Z[None]); iu=onp.triu(onp.ones((N,N)),1)
SAME=(ds>900)&(dz<80)&(iu>0); OVER=(ds>900)&(dz>=80)&(iu>0)
low=Z<80; OW=.004
def unpack(v): return v.reshape(N,2)
def cost(v,w,pit):
    P=unpack(v); h=L0/N
    d=np.roll(P,-1,0)-P; l=np.sqrt(np.sum(d**2,1)+1e-6)
    c=np.sum((l/h-1)**2)*200
    t=d/l[:,None]; tp=np.roll(t,1,0)
    k=(tp[:,0]*t[:,1]-tp[:,1]*t[:,0])/h*1000.          # 1/m
    c=c+0.35*np.sum(k**2)/N*10+ 4*np.sum(np.maximum(0,np.abs(k)-1.45)**2)
    dk=(np.roll(k,-1)-k)/(h/1000); c=c+0.02*np.sum(dk**2)/N*10
    D=np.sqrt(np.sum((P[:,None]-P[None])**2,2)+1.)
    c=c+w*np.sum(np.where(SAME,np.maximum(0,SEP-D)**2,0))/1e4
    c=c+OW*np.sum(np.where(OVER,np.maximum(0,340-D)**2,0))/1e4   # soft: avoid driving under the deck
    for a,B in((0,BX),(1,BY)): c=c+w*np.sum(np.maximum(0,EDGE-P[:,a])**2+np.maximum(0,P[:,a]-B+EDGE)**2)/1e3
    if pit:
        x,y=P[:,0],P[:,1]; # low passes stay out of the pit strip above the main straight
        inx=1/(1+np.exp(-(x-2000)/80))/(1+np.exp((x-4200)/80))
        c=c+w*np.sum(np.where(low,inx*np.maximum(0,800-y)*np.maximum(0,y-240),0))/1e5
    return c
def init(ph,A,ins,mir):
    n=400; pts=[]
    q=onp.linspace(0,2*onp.pi,n,endpoint=False)
    def bean(sg,ins):
        a=2750-ins;b=1000-ins; ex=.62
        x=3000+a*onp.sign(onp.cos(q))*onp.abs(onp.cos(q))**ex; y=onp.sign(onp.sin(q))*onp.abs(onp.sin(q))**ex*b
        g=onp.exp(-((x-3000)/900)**2); y=onp.where(y*sg>0,y-sg*A*g,y); return onp.c_[x,1250+y]
    i=int(ph*n); a=onp.roll(bean(1,0),-i,0); b=onp.roll(bean(-1,ins),-i,0)
    P=onp.r_[a,b]
    # blend at joints
    for _ in range(60): P=(onp.roll(P,1,0)+2*P+onp.roll(P,-1,0))/4
    e=onp.r_[0,onp.cumsum(onp.linalg.norm(onp.roll(P,-1,0)-P,axis=1))]; Q=onp.r_[P,P[:1]]
    u=onp.arange(N)*e[-1]/N; return onp.c_[onp.interp(u,e,Q[:,0]),onp.interp(u,e,Q[:,1])]
def stats(P):
    d=onp.roll(P,-1,0)-P; l=onp.linalg.norm(d,axis=1); t=d/l[:,None]; tp=onp.roll(t,1,0)
    k=onp.arcsin(tp[:,0]*t[:,1]-tp[:,1]*t[:,0])/l; D=onp.linalg.norm(P[:,None]-P[None],axis=2)
    cov=((onp.where((ds>900)&(Z[None]-Z[:,None]>=80),D,1e9).min(1))<140).mean()
    return dict(lap=round(l.sum()/1000,2),Rmin=round(1/onp.abs(k).max()),sep=round(D[SAME].min()),
      edge=round(min(P.min(),BX-P[:,0].max(),BY-P[:,1].max())),cov=round(float(cov),3),tight=round(float((onp.abs(k)>1/600).mean()),2))
if __name__=="__main__":
    v=init(.375,900,200,0).ravel()
    for w in (.3,3,20):
        r=minimize(value_and_grad(lambda v:cost(v,w,True)),v,jac=True,method='L-BFGS-B',options=dict(maxiter=900,maxfun=1000)); v=r.x
    P=v.reshape(N,2); print({k:float(x) for k,x in stats(P).items()})
    json.dump(dict(_doc="300 centreline points (mm), equal spacing, driving order; point 0 = foot of the down-ramp",pts=P.round(1).tolist()),open("centreline_v3.json","w"))
