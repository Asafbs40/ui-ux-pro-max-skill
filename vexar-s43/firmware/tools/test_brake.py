"""The brake code of vexar_car.ino, cut out and compiled on a PC: how the car slows when the driver lets go, pulls the
brake half, turns while braking, and when the link is lost.   python test_brake.py   (needs g++)"""
import os, re, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(H, "..", "vexar_car", "vexar_car.ino"), encoding="utf8").read()
cut = lambda a, b: s[s.index(a):s.index(b, s.index(a))]
src = r'''#include <cmath>
#include <cstdint>
#include <cstdio>
#define taskENTER_CRITICAL(x)
#define taskEXIT_CRITICAL(x)
''' + "\n".join(re.findall(r"^#define (?:THROTTLE_MAX|WB_M|LOCK_DEG|VEST_TAU_UP|VEST_TAU_DN|MU_EST|REAR_BRAKE_SHARE|COAST_MS2|STOPPED_MMS|BRAKE_FLOOR_MS2|REVERSE_SHARE)\b.*$", s, re.M)) + "\n" + cut("struct SpeedClass", "#define N_CLASSES") + r'''
static int speedClass=1; static float vbat=4.0f; static int calMmsPerV=448; static bool failsafe=false; static int8_t cmdSteer=0,cmdThrottle=0;
static uint32_t driveMs=0; static float thrOut=0,vEst=0,steerOutFrac=0; static int steerPct=100; static float D=0; static void setSteer(int8_t){} static void setMotor(float d){D=d;}
''' + cut("static float dutyLimit()", "static void updateLights") + r'''
static void run(const char*n,int cls,int thr,int st,bool fs){ speedClass=cls;failsafe=false;driveMs=0;thrOut=vEst=steerOutFrac=0;cmdSteer=0;cmdThrottle=100;uint32_t t=5;for(;t<4000;t+=5)driveUpdate(t); cmdSteer=st;for(;t<4300;t+=5)driveUpdate(t);
 float v0=vEst,mm=0,peak=0,use=0;cmdThrottle=thr;failsafe=fs;uint32_t t0=t;bool rev=false; for(;t<t0+3000&&vEst>60;t+=5){float v=vEst;driveUpdate(t);float a=(v-vEst)/5.0f,vm=v/1000,lat=vm*vm*tanf(fabsf(steerOutFrac)*LOCK_DEG*0.0174533f)/WB_M,g=MU_EST*9.81f;peak=fmaxf(peak,a);use=fmaxf(use,a/(0.6f*sqrtf(fmaxf(1e-3f,g*g-lat*lat))));if(D<0)rev=true;mm+=vEst*0.005f;}
 printf("%s %.0f %.0f %u %.2f %.2f %d\n",n,v0,mm,t-t0,peak,use,rev); }
int main(){ for(int c=0;c<3;c++){const char*k[]={"ROOKIE","PRO","RACE"};char b[40];int T[]={0,-30,-60,-100};for(int i=0;i<4;i++)for(int s=0;s<=100;s+=100){sprintf(b,"%s,%d,%d",k[c],T[i],s);run(b,c,T[i],s,false);}sprintf(b,"%s,failsafe,0",k[c]);run(b,c,0,0,true);} }'''
with tempfile.TemporaryDirectory() as d:
    f = os.path.join(d, "t.cpp"); open(f, "w").write(src); subprocess.run(["g++", "-O1", "-o", f[:-4], f], check=True); out = subprocess.run([f[:-4]], capture_output=True, text=True, check=True).stdout
print("class,throttle,steer   from mm/s   mm to stop   ms   peak m/s2   share of the rear tyres' grip   reversed while rolling"); print(out)
R = {r.split()[0]: list(map(float, r.split()[1:])) for r in out.splitlines()}; bad = 0
def ok(n, c):
    global bad; bad += not c; print("ok  " if c else "FAIL", n)
for c in ("ROOKIE", "PRO", "RACE"):
    ok(c + ": more brake, shorter stop", R[c + ",0,0"][1] > R[c + ",-30,0"][1] > R[c + ",-60,0"][1] > R[c + ",-100,0"][1])
    # RACE at full lock asks for 0.95 g sideways, more than the 0.9 assumed: no braking fits the circle there, so only the straight is judged
    ok(c + ": the rear tyres keep rolling", all(v[4] <= 1 for k, v in R.items() if k.startswith(c) and "failsafe" not in k and (c != "RACE" or k.endswith(",0"))))
    ok(c + ": it stops, also with the wheels held at full lock", all(v[2] < 2500 for k, v in R.items() if k.startswith(c)))
    ok(c + ": no reverse while rolling", not any(v[5] for k, v in R.items() if k.startswith(c)))
    ok(c + ": a lost link stops the car at least as short as the full brake", R[c + ",failsafe,0"][1] <= R[c + ",-100,0"][1] + 1)
sys.exit(bool(bad))
