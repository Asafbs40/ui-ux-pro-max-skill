"""Height lines of the track model (public/img/summit-contours.svg) and src/lib/summit-lap.ts for the home page console.
python summit_contours.py <app folder> <trace.json from lap_trace.mjs>   (numpy, scipy, contourpy)"""
import sys,json,gzip,numpy as np,contourpy
from scipy.ndimage import gaussian_filter,distance_transform_edt
A=sys.argv[1].rstrip('/')+'/'
J=json.load(open(A+'public/sim/summit.json'));b=open(A+'public/sim/summit.bin','rb').read()
if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
def V(m):
    P=np.frombuffer(b,'u2',m['n']*3,m['p']).reshape(3,-1);return np.stack([m['lo'][a]+(np.cumsum(P[a].astype('u8'))&65535)/65535*m['sp'][a] for a in range(3)],1)
g=10;W,H=600,250;Z=np.full((H+1,W+1),-1.)
for m in J['meshes']:
    if m['k'].startswith('terrain'):
        v=V(m);i=np.clip((v[:,0]/g).round().astype(int),0,W);j=np.clip((v[:,1]/g).round().astype(int),0,H);np.maximum.at(Z,(j,i),v[:,2])
miss=Z<0;k=distance_transform_edt(miss,return_distances=False,return_indices=True);Z=Z[tuple(k)];Z=gaussian_filter(Z,3.2);print(Z.max(),miss.mean())
# seen from the south side, from above: y flattened, height lifted
P=lambda x,y,z:(x/10,250-(y*.062+z*.30)+0)
def simp(p,e=.55):
    if len(p)<3:return p
    d=p[-1]-p[0];n=np.hypot(*d);q=p-p[0];D=abs(d[0]*q[:,1]-d[1]*q[:,0])/n if n>1e-6 else np.hypot(*q.T);i=D.argmax()
    return np.vstack([simp(p[:i+1],e)[:-1],simp(p[i:],e)]) if D[i]>e else p[[0,-1]]
C=contourpy.contour_generator(np.arange(W+1)*10,np.arange(H+1)*10,Z);o=[]
for z in range(15,420,18):
    for l in C.lines(z):
        if len(l)<22:continue
        X,Y=P(l[:,0],l[:,1],z);q=simp(np.stack([X,Y],1));o.append((z,'M'+' '.join(f'{a:.1f} {c:.1f}' for a,c in q)))
t=json.load(open(sys.argv[2]));T=np.array(t['o']);X,Y=P(T[:,0],T[:,1],T[:,2]);print('track box',X.min(),X.max(),Y.min(),Y.max())
ys=[float(v) for _,d in o for v in d[1:].split()[1::2]];print('y',min(ys),max(ys))
t0=int(min(ys)-4);h=int(max(max(ys),Y.max())+6-t0);box=f'0 {t0} 600 {h}';print(box)
s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" fill="none" stroke="#d1d5db" stroke-width=".7" stroke-linejoin="round">'+''.join(f'<path d="{d}" opacity="{.20+.5*z/420:.2f}"/>' for z,d in o)+'</svg>'
open(A+'public/img/summit-contours.svg','w').write(s);print(len(s),len(gzip.compress(s.encode())))
rows=',\n'.join('  ['+', '.join(f'[{a:.1f}, {c:.1f}, {int(q[2])}, {int(q[3])}]' for a,c,q in zip(X[i:i+5],Y[i:i+5],T[i:i+5]))[1:] for i in range(0,len(T),5)).replace('\n  [','\n  [')
open(A+'src/lib/summit-lap.ts','w').write(f'''// One clean flying lap of the computer driver in the simulator on VEXAR Summit, a point every {t['ms']/len(T)/1000:.1f} s.
// Each point: x and y in the drawing of public/img/summit-contours.svg, height above the lowest road in mm, speed in mm/s.
// The contour lines come from the terrain of the track model, one every 18 mm.
export const LAP_MS = {t['ms']};
export const LAP_STEP_MS = 200;
export const LAP_BOX = "{box}";
export const LAP: readonly (readonly [number, number, number, number])[] = [
'''+',\n'.join('  '+', '.join(f'[{a:.1f}, {c:.1f}, {int(q[2])}, {int(q[3])}]' for a,c,q in zip(X[i:i+4],Y[i:i+4],T[i:i+4])) for i in range(0,len(T),4))+',\n];\n')
