"""Mutation tests: plausible WRONG simulations must be rejected by the checkers."""
import sys, os, random, tempfile, math, numpy as np
sys.path.insert(0, '/workspace/halo/mix_v3_mathphys/gen')
import simspecs, refsol
from scipy.integrate import solve_ivp

def P(key, sd=3): return simspecs.SPECS[key]['build'](random.Random(1000 + sd))['params']
def chk(key, out, p):
    with tempfile.TemporaryDirectory() as td:
        fp = os.path.join(td, 'l.npz'); np.savez(fp, **out); return simspecs.run_check(key, fp, p)

muts = {}
# 1 double pendulum: classic wrong EOM (sign error in coupling term) -- our showcase failure
def m_pend2(p):
    m1,m2,l1,l2,g=p['m1'],p['m2'],p['l1'],p['l2'],p['g']; t=np.linspace(0,p['T'],p['n'])
    def rhs(_,y):
        A,B,W1,W2=y; dd=A-B; den=2*m1+m2-m2*np.cos(2*dd)
        return [W1,W2,(-g*(2*m1+m2)*np.sin(A)-m2*g*np.sin(A-2*B)+2*np.sin(dd)*m2*(W2**2*l2+W1**2*l1*np.cos(dd)))/(l1*den),
                (2*np.sin(dd)*(W1**2*l1*(m1+m2)+g*(m1+m2)*np.cos(A)+W2**2*l2*m2*np.cos(dd)))/(l2*den)]
    s=solve_ivp(rhs,(0,p['T']),[p['a0'],p['b0'],0,0],t_eval=t,method='DOP853',rtol=1e-10,atol=1e-10)
    return dict(t=t,state=s.y.T,m1=m1,m2=m2,l1=l1,l2=l2,g=g)
muts['pendulum2 wrong-EOM'] = ('pendulum2', m_pend2)
# 2 double pendulum: right EOM but explicit Euler -> energy drift
def m_pend2_euler(p):
    o = refsol.r_pendulum2(p); m1,m2,l1,l2,g=p['m1'],p['m2'],p['l1'],p['l2'],p['g']
    y=np.array([p['a0'],p['b0'],0,0.]); t=o['t']; dt=t[1]-t[0]; S=[]
    for _ in t:
        S.append(y.copy()); A,B,W1,W2=y; dd=A-B; den=2*m1+m2-m2*np.cos(2*dd)
        a1=(-g*(2*m1+m2)*np.sin(A)-m2*g*np.sin(A-2*B)-2*np.sin(dd)*m2*(W2**2*l2+W1**2*l1*np.cos(dd)))/(l1*den)
        a2=(2*np.sin(dd)*(W1**2*l1*(m1+m2)+g*(m1+m2)*np.cos(A)+W2**2*l2*m2*np.cos(dd)))/(l2*den)
        y=y+dt*np.array([W1,W2,a1,a2])
    o['state']=np.array(S); return o
muts['pendulum2 euler-drift'] = ('pendulum2', m_pend2_euler)
# 3 kepler with RK-free forward Euler (secular drift)
def m_kep(p):
    o=refsol.r_kepler(p); t=o['t']; dt=(t[1]-t[0])/20; GM=p['GM']; x=o['pos'][0].copy(); v=o['vel'][0].copy(); X=[];V=[]
    for i in range(len(t)):
        X.append(x.copy()); V.append(v.copy())
        for _ in range(20):
            a=-GM*x/np.linalg.norm(x)**3; x=x+dt*v; v=v+dt*a
    o['pos']=np.array(X); o['vel']=np.array(V); return o
muts['kepler forward-euler'] = ('kepler', m_kep)
# 4 kepler with RK4 coarse (non-symplectic secular drift)
def m_kep_rk4(p):
    GM=p['GM']; o=refsol.r_kepler(p); t=o['t']
    s=solve_ivp(lambda _,y:[y[2],y[3],*(-GM*y[:2]/np.linalg.norm(y[:2])**3)],(0,t[-1]),[*o['pos'][0],*o['vel'][0]],
                t_eval=t,method='RK45',rtol=1e-5,atol=1e-7)
    o['pos']=s.y[:2].T; o['vel']=s.y[2:].T; return o
muts['kepler loose-RK45'] = ('kepler', m_kep_rk4)
# 5 toomre: test particles but intruder mass ignored for the disk (no tidal force) -> no tail
def m_toomre(p):
    q=dict(p); q['Mratio']=1e-6; o=refsol.r_toomre(q); o2=refsol.r_toomre(p); o2['parts']=o['parts']-o['centres'][:,0:1]+o2['centres'][:,0:1]; return o2
muts['toomre no-tide'] = ('toomre', m_toomre)
# 6 toomre: disk set up with wrong circular speed (unstable disk)
def m_toomre2(p):
    o=refsol.r_toomre(p); q=o['parts']; c=o['centres'][:,0:1]; rel=q-c
    blow=np.linspace(1,2.5,len(q))[:,None,None]; o['parts']=c+rel*blow; return o
muts['toomre unstable-disk'] = ('toomre', m_toomre2)
# 7 wave: CFL violation -> blows up
def m_wave(p):
    c,L,nx=p['c'],p['L'],p['nx']; x=np.linspace(0,L,nx); dx=x[1]-x[0]; dt=1.2*dx/c; nst=int(math.ceil(p['T']/dt))
    u0=np.sin(np.pi*x/L)+1e-6*np.random.default_rng(0).standard_normal(nx); u0[0]=u0[-1]=0; up=u0.copy(); u=u0.copy(); r2=(c*dt/dx)**2
    U=[];T=[]; snaps=set(np.linspace(0,nst,p['nsnap']).round().astype(int).tolist())
    for n_ in range(nst+1):
        if n_ in snaps: U.append(u.copy()); T.append(n_*dt)
        un=np.zeros_like(u); un[1:-1]=2*u[1:-1]-up[1:-1]+r2*(u[2:]-2*u[1:-1]+u[:-2]); up=u; u=un
    return dict(x=x,t=np.array(T),u=np.array(U[:p['nsnap']]),c=c,L=L)
muts['wave CFL-violation'] = ('wave', m_wave)
# 8 heat: wrong diffusivity (factor 2)
def m_heat(p):
    q=dict(p); q['alpha']=2*p['alpha']; o=refsol.r_heat(q); o['alpha']=p['alpha']; return o
muts['heat wrong-alpha'] = ('heat', m_heat)
# 9 lbm: forcing applied without the half-step velocity shift and doubled g -> wrong profile
def m_lbm(p):
    q=dict(p); q['g']=2*p['g']; o=refsol.r_lbm(q); o['g']=p['g']; return o
muts['lbm wrong-forcing'] = ('lbm', m_lbm)
# 10 lbm: NaN blowup (tau too close to 0.5 with large force)
def m_lbm_nan(p):
    o=refsol.r_lbm(p); o['ux']=o['ux'].copy(); o['ux'][3]=np.nan; return o
muts['lbm NaN'] = ('lbm', m_lbm_nan)
# 11 schrod: forgot the 1/2 in kinetic phase
def m_sch(p):
    o=refsol.r_schrod(p); x=o['x']; dx=x[1]-x[0]; k=2*np.pi*np.fft.fftfreq(len(x),dx)
    psi=np.exp(-x**2/(2*p['sigma']**2))*np.exp(1j*p['k0']*x); psi/=np.sqrt((abs(psi)**2).sum()*dx)
    o['psi_abs2']=np.array([abs(np.fft.ifft(np.fft.fft(psi)*np.exp(-1j*k**2*tt)))**2 for tt in o['t']]); return o
muts['schrod missing-1/2'] = ('schrod', m_sch)
# 12 cloth: logs fake energy (constant) while the state is undamped-explicit-Euler unstable
def m_cloth(p):
    o=refsol.r_cloth(p); o['energy']=np.full_like(o['energy'],o['energy'][0]); o['vel']=o['vel']*1.3; return o
muts['cloth faked-energy'] = ('cloth', m_cloth)
# 13 gyro: wrong sign in Euler equations
def m_gyro(p):
    I=np.array([p['I1'],p['I2'],p['I3']]); t=np.linspace(0,p['T'],p['n'])
    s=solve_ivp(lambda _,y:[(I[1]-I[2])*y[1]*y[2]/I[0],-(I[2]-I[0])*y[2]*y[0]/I[1],(I[0]-I[1])*y[0]*y[1]/I[2]],(0,p['T']),list(p['w0']),t_eval=t,method='DOP853',rtol=1e-11,atol=1e-11)
    return dict(t=t,omega=s.y.T,I1=p['I1'],I2=p['I2'],I3=p['I3'])
muts['gyro sign-error'] = ('gyro', m_gyro)
# 14 drag: linear instead of quadratic drag
def m_drag(p):
    o=refsol.r_drag(p); k,m,g=p['k'],p['mass'],p['g']; t=o['t']
    s=solve_ivp(lambda _,y:[y[2],y[3],-k*y[2]/m,-g-k*y[3]/m],(0,t[-1]),[0,0,*o['vel'][0]],t_eval=t,method='DOP853',rtol=1e-11,atol=1e-11)
    o['pos']=s.y[:2].T; o['vel']=s.y[2:].T; return o
muts['drag linear-not-quadratic'] = ('drag', m_drag)
# 15 hohmann: second burn omitted (stays elliptical)
def m_hoh(p):
    q=dict(p); o=refsol.r_hohmann(p)
    mu,r1,r2=p['mu'],p['r1'],p['r2']; x=o['pos'][0].copy(); v=o['vel'][0].copy(); t=o['t']; dt=(t[1]-t[0])/40; X=[];V=[]
    a_=-mu*x/np.linalg.norm(x)**3
    for i in range(len(t)):
        X.append(x.copy()); V.append(v.copy())
        for _ in range(40): v=v+0.5*dt*a_; x=x+dt*v; a_=-mu*x/np.linalg.norm(x)**3; v=v+0.5*dt*a_
    o['pos']=np.array(X); o['vel']=np.array(V); return o
muts['hohmann no-2nd-burn'] = ('hohmann', m_hoh)
# 16 ising: fabricated smooth curve with wrong Tc
def m_ising(p):
    T=np.linspace(1.5,3.5,21); return dict(T=T,m_abs=1/(1+np.exp((T-3.2)*8)),e_mean=-2+np.clip(T-1.5,0,2)*0.6,L=p['L'],sweeps=p['sweeps'])
muts['ising wrong-Tc'] = ('ising', m_ising)
# 17 granular: no disk-disk contacts (fall through each other)
def m_gran(p):
    o=refsol.r_granular(p); X=o['pos'].copy(); X[-1,:,0]=0.011+0.022*(np.arange(p['n'])%p['cols']); X[-1,:,1]=0.0101
    o['pos']=X; o['vel'][-1]=0; o['energy'][-1]=0.5*p['mass']*0+p['mass']*p['g']*X[-1,:,1].sum(); return o
muts['granular no-contacts'] = ('granular', m_gran)
# 18 logistic: Lyapunov using log(r) only
def m_log(p):
    o=refsol.r_logistic(p); o['lyap']=np.log(o['r'])-0.9; return o
muts['logistic wrong-lyap'] = ('logistic', m_log)

sel = sys.argv[1:]
bad = 0
for name, (key, fn) in muts.items():
    if sel and key not in sel: continue
    p = P(key)
    try:
        out = fn(p); ok, det = chk(key, out, p)
    except Exception as e:
        ok, det = False, f'(mutant crashed {type(e).__name__}: {e})'
    flag = 'CAUGHT ' if not ok else 'MISSED!'
    bad += ok
    print(f'{flag} {name:28s} -> {det}', flush=True)
print('missed:', bad)
