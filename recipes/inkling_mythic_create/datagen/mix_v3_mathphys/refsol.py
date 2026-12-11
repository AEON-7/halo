#!/usr/bin/env python3
"""Reference (known-correct) solvers used ONLY to validate the checkers. Not training data."""
import numpy as np, math
from scipy.integrate import solve_ivp

def ref(key, p):
    f = globals()['r_' + key]
    return f(p)

def r_pendulum1(p):
    L, g = p['L'], p['g']; t = np.linspace(0, p['T'], p['n'])
    s = solve_ivp(lambda _, y: [y[1], -(g/L)*np.sin(y[0])], (0, p['T']), [p['th0'], 0], t_eval=t, method='DOP853', rtol=1e-12, atol=1e-12)
    return dict(t=t, theta=s.y[0], omega=s.y[1], L=L, g=g)

def r_pendulum2(p):
    m1,m2,l1,l2,g = p['m1'],p['m2'],p['l1'],p['l2'],p['g']; t=np.linspace(0,p['T'],p['n'])
    def rhs(_,y):
        A,B,W1,W2=y; dd=A-B; den=2*m1+m2-m2*np.cos(2*dd)
        return [W1,W2,(-g*(2*m1+m2)*np.sin(A)-m2*g*np.sin(A-2*B)-2*np.sin(dd)*m2*(W2**2*l2+W1**2*l1*np.cos(dd)))/(l1*den),
                (2*np.sin(dd)*(W1**2*l1*(m1+m2)+g*(m1+m2)*np.cos(A)+W2**2*l2*m2*np.cos(dd)))/(l2*den)]
    s=solve_ivp(rhs,(0,p['T']),[p['a0'],p['b0'],0,0],t_eval=t,method='DOP853',rtol=1e-12,atol=1e-12)
    return dict(t=t,state=s.y.T,m1=m1,m2=m2,l1=l1,l2=l2,g=g)

def r_driven(p):
    q,A,wd=p['q'],p['A'],p['wd']; t=np.linspace(0,p['T'],p['n'])
    s=solve_ivp(lambda tt,y:[y[1],-q*y[1]-np.sin(y[0])+A*np.cos(wd*tt)],(0,p['T']),[0.2,0],t_eval=t,method='DOP853',rtol=1e-11,atol=1e-11)
    return dict(t=t,theta=s.y[0],omega=s.y[1],q=q,A=A,wd=wd)

def r_coupled(p):
    k,kc,m=p['k'],p['kc'],p['m']; t=np.linspace(0,p['T'],p['n'])
    def rhs(_,y):
        x1,x2,v1,v2=y
        return [v1,v2,(-k*x1+kc*(x2-x1))/m,(-k*x2-kc*(x2-x1))/m]
    s=solve_ivp(rhs,(0,p['T']),[0.1,0,0,0],t_eval=t,method='DOP853',rtol=1e-12,atol=1e-12)
    return dict(t=t,x=s.y[:2].T,v=s.y[2:].T,k=k,kc=kc,m=m)

def r_kepler(p):
    GM,a,e=p['GM'],p['a'],p['e']; ra=a*(1+e); va=math.sqrt(GM*(1-e)/(a*(1+e)))
    Tk=2*np.pi*math.sqrt(a**3/GM); Tt=p['norb']*Tk
    # symplectic leapfrog, fine step, sampled
    nst=2500*p['norb']; dt=Tt/nst; x=np.array([ra,0.]); v=np.array([0.,va])
    out_t=np.linspace(0,Tt,p['n']); idx=np.round(out_t/dt).astype(int)
    keep=set(idx.tolist()); X=[];V=[];T=[]
    def acc(x): r=np.linalg.norm(x); return -GM*x/r**3
    a_=acc(x)
    for i in range(nst+1):
        if i in keep: X.append(x.copy());V.append(v.copy());T.append(i*dt)
        v=v+0.5*dt*a_; x=x+dt*v; a_=acc(x); v=v+0.5*dt*a_
    return dict(t=np.array(T),pos=np.array(X),vel=np.array(V),GM=GM,a=a,e=e)

def r_nbody(p):
    N,G,eps=p['N'],p['G'],p['soft']; rng=np.random.default_rng(p['seed'])
    th=rng.uniform(0,2*np.pi,N); r=np.sqrt(rng.uniform(0,1,N))
    x=np.stack([r*np.cos(th),r*np.sin(th)],1); v=rng.normal(0,0.1,(N,2)); m=np.full(N,1.0/N)
    v-=(m[:,None]*v).sum(0)/m.sum()
    def acc(x):
        dx=x[None,:,:]-x[:,None,:]; r2=(dx**2).sum(-1)+eps**2; inv=r2**-1.5; np.fill_diagonal(inv,0)
        return G*(dx*(m[None,:,None]*inv[:,:,None])).sum(1)
    nst=20000; dt=p['T']/nst; out=np.linspace(0,p['T'],p['n']); idx=set(np.round(out/dt).astype(int).tolist())
    X=[];V=[];T=[]; a=acc(x)
    for i in range(nst+1):
        if i in idx: X.append(x.copy());V.append(v.copy());T.append(i*dt)
        v=v+0.5*dt*a; x=x+dt*v; a=acc(x); v=v+0.5*dt*a
    return dict(t=np.array(T),pos=np.array(X),vel=np.array(V),mass=m,G=G,soft=eps)

def r_drag(p):
    k,m,g=p['k'],p['mass'],p['g']; th=math.radians(p['ang'])
    def rhs(_,y): sp=math.hypot(y[2],y[3]); return [y[2],y[3],-k*sp*y[2]/m,-g-k*sp*y[3]/m]
    ev=lambda _,y:y[1]; ev.terminal=True; ev.direction=-1
    y0=[0,0,p['v0']*math.cos(th),p['v0']*math.sin(th)]
    s0=solve_ivp(rhs,(0,1e4),y0,events=ev,method='DOP853',rtol=1e-12,atol=1e-12,first_step=1e-6)
    tf=float(s0.t_events[0][0]); t=np.linspace(0,tf,p['n'])
    s=solve_ivp(rhs,(0,tf),y0,t_eval=t,method='DOP853',rtol=1e-12,atol=1e-12)
    return dict(t=t,pos=s.y[:2].T,vel=s.y[2:].T,k=k,mass=m,g=g,v0=p['v0'],ang=p['ang'])

def r_wave(p):
    c,L,nx=p['c'],p['L'],p['nx']; x=np.linspace(0,L,nx); dx=x[1]-x[0]
    dt=0.5*dx/c; nst=int(math.ceil(p['T']/dt)); dt=p['T']/nst
    snaps=np.linspace(0,nst,p['nsnap']).round().astype(int); sset={int(s):i for i,s in enumerate(snaps)}
    r2=(c*dt/dx)**2; u0=np.sin(np.pi*x/L); u_prev=u0.copy()
    u=u0.copy(); u[1:-1]=u0[1:-1]+0.5*r2*(u0[2:]-2*u0[1:-1]+u0[:-2])
    U=np.zeros((p['nsnap'],nx)); T=np.zeros(p['nsnap'])
    if 0 in sset: U[sset[0]]=u0; T[sset[0]]=0
    for n in range(1,nst+1):
        if n in sset: U[sset[n]]=u; T[sset[n]]=n*dt
        un=np.zeros_like(u); un[1:-1]=2*u[1:-1]-u_prev[1:-1]+r2*(u[2:]-2*u[1:-1]+u[:-2]); u_prev=u; u=un
    return dict(x=x,t=T,u=U,c=c,L=L)

def r_heat(p):
    a,L,nx=p['alpha'],p['L'],p['nx']; x=np.linspace(0,L,nx); dx=x[1]-x[0]
    dt=0.4*dx*dx/a; nst=int(math.ceil(p['T']/dt)); dt=p['T']/nst
    snaps=np.linspace(0,nst,p['nsnap']).round().astype(int); sset={int(s):i for i,s in enumerate(snaps)}
    u=np.sin(np.pi*x/L); U=np.zeros((p['nsnap'],nx)); T=np.zeros(p['nsnap']); r=a*dt/dx/dx
    for n in range(0,nst+1):
        if n in sset: U[sset[n]]=u; T[sset[n]]=n*dt
        un=u.copy(); un[1:-1]=u[1:-1]+r*(u[2:]-2*u[1:-1]+u[:-2]); un[0]=un[-1]=0; u=un
    return dict(x=x,t=T,u=U,alpha=a,L=L)

def r_charged(p):
    q,m,B,E=p['q'],p['m'],p['B'],p['E']; Bv=np.array([0,0,B]); Ev=np.array([E,0,0])
    nst=200000; dt=p['T']/nst; out=np.linspace(0,p['T'],p['n']); idx=set(np.round(out/dt).astype(int).tolist())
    x=np.zeros(3); v=np.array([p['vperp'],0,0.]); X=[];V=[];T=[]
    for i in range(nst+1):
        if i in idx: X.append(x.copy());V.append(v.copy());T.append(i*dt)
        vm=v+q*Ev/m*dt/2; tt=q*Bv/m*dt/2; s=2*tt/(1+tt@tt)
        vp=vm+np.cross(vm,tt); vpl=vm+np.cross(vp,s); v=vpl+q*Ev/m*dt/2; x=x+v*dt
    return dict(t=np.array(T),pos=np.array(X),vel=np.array(V),q=q,m=m,B=B,E=E)

def r_ising(p):
    Lz=p['L']; rng=np.random.default_rng(p['seed']); Ts=np.linspace(1.5,3.5,21)
    s=np.ones((Lz,Lz),int); MA=[];EM=[]
    ii,jj=np.meshgrid(np.arange(Lz),np.arange(Lz),indexing='ij')
    for T in Ts:
        for _ in range(300):
            for par in (0,1):
                mask=((ii+jj)%2==par)
                nb=np.roll(s,1,0)+np.roll(s,-1,0)+np.roll(s,1,1)+np.roll(s,-1,1)
                dE=2*s*nb; acc=(dE<=0)|(rng.random(s.shape)<np.exp(-dE/T)); s=np.where(mask&acc,-s,s)
        ms=[];es=[]
        for _ in range(p['sweeps']//10):
            for par in (0,1):
                mask=((ii+jj)%2==par)
                nb=np.roll(s,1,0)+np.roll(s,-1,0)+np.roll(s,1,1)+np.roll(s,-1,1)
                dE=2*s*nb; acc=(dE<=0)|(rng.random(s.shape)<np.exp(-dE/T)); s=np.where(mask&acc,-s,s)
            ms.append(abs(s.mean())); es.append(-(s*(np.roll(s,1,0)+np.roll(s,1,1))).mean())
        MA.append(np.mean(ms)); EM.append(np.mean(es))
    return dict(T=Ts,m_abs=np.array(MA),e_mean=np.array(EM),L=Lz,sweeps=p['sweeps'])

def r_schrod(p):
    nx=p['nx']; L=p['L']; x=np.linspace(-L/2,L/2,nx,endpoint=False); dx=x[1]-x[0]
    k=2*np.pi*np.fft.fftfreq(nx,dx); sig,k0=p['sigma'],p['k0']
    psi=np.exp(-x**2/(2*sig**2))*np.exp(1j*k0*x); psi/=np.sqrt((abs(psi)**2).sum()*dx)
    ts=np.linspace(0,p['T'],p['nsnap']); PA=[];NR=[]
    for tt in ts:
        ph=np.fft.ifft(np.fft.fft(psi)*np.exp(-0.5j*k**2*tt)); PA.append(abs(ph)**2); NR.append((abs(ph)**2).sum()*dx)
    return dict(x=x,t=ts,psi_abs2=np.array(PA),norm=np.array(NR),k0=k0,sigma=sig)

def r_lbm(p):
    nx,ny,tau,g=p['nx'],p['ny'],p['tau'],p['g']
    w=np.array([4/9]+[1/9]*4+[1/36]*4); cx=np.array([0,1,0,-1,0,1,-1,-1,1]); cy=np.array([0,0,1,0,-1,1,1,-1,-1])
    opp=[0,3,4,1,2,7,8,5,6]; rho=np.ones((ny,nx)); ux=np.zeros((ny,nx)); uy=np.zeros((ny,nx))
    def feq(rho,ux,uy):
        cu=3*(cx[:,None,None]*ux+cy[:,None,None]*uy); usq=1.5*(ux**2+uy**2)
        return w[:,None,None]*rho*(1+cu+0.5*cu**2-usq)
    f=feq(rho,ux,uy); RH=[];T=[]
    solid=np.zeros((ny,nx),bool); solid[0,:]=True; solid[-1,:]=True
    for it in range(p['steps']):
        rho=f.sum(0); ux=(f*cx[:,None,None]).sum(0)/rho+ tau*g/rho; uy=(f*cy[:,None,None]).sum(0)/rho
        ux[solid]=0; uy[solid]=0
        f=f-(f-feq(rho,ux,uy))/tau
        for i in range(9): f[i]=np.roll(np.roll(f[i],cx[i],1),cy[i],0)
        bnd=f[:,solid]; f[:,solid]=bnd[opp]
        if it%200==0: RH.append(f[:,~solid].sum()); T.append(it)
    rho=f.sum(0); uxp=((f*cx[:,None,None]).sum(0)/rho+0.5*g/rho)
    prof=uxp[:,nx//2].copy(); prof[0]=0; prof[-1]=0
    return dict(ux=prof,rho_mean=np.array(RH)/RH[0]*1.0,t=np.array(T),tau=tau,g=g,nx=nx,ny=ny)

def r_cloth(p):
    n,k,c,m,g,L0=p['n'],p['k'],p['damp'],p['m'],p['g'],p['L0']
    x=np.stack([np.arange(n)*L0,np.zeros(n)],1).astype(float); v=np.zeros((n,2))
    nst=int(p['T']/2e-4); dt=p['T']/nst; out=np.linspace(0,p['T'],p['nrec']); idx=set(np.round(out/dt).astype(int).tolist())
    def force(x,v):
        F=np.zeros_like(x); F[:,1]-=m*g; F-=c*v
        d=x[1:]-x[:-1]; ln=np.linalg.norm(d,axis=1,keepdims=True); fs=k*(ln-L0)*d/ln
        F[:-1]+=fs; F[1:]-=fs; return F
    X=[];V=[];T=[];E=[]
    def energy(x,v):
        d=x[1:]-x[:-1]; ln=np.linalg.norm(d,axis=1)
        return 0.5*m*(v**2).sum()+m*g*x[:,1].sum()+0.5*k*((ln-L0)**2).sum()
    for i in range(nst+1):
        if i in idx: X.append(x.copy());V.append(v.copy());T.append(i*dt);E.append(energy(x,v))
        a=force(x,v)/m; a[0]=0; v=v+dt*a; v[0]=0; x=x+dt*v; x[0]=0
    return dict(t=np.array(T),pos=np.array(X),vel=np.array(V),energy=np.array(E),k=k,damp=c,m=m,L0=L0)

def r_gyro(p):
    I=np.array([p['I1'],p['I2'],p['I3']]); t=np.linspace(0,p['T'],p['n'])
    def rhs(_,y): return [(I[1]-I[2])*y[1]*y[2]/I[0],(I[2]-I[0])*y[2]*y[0]/I[1],(I[0]-I[1])*y[0]*y[1]/I[2]]
    s=solve_ivp(rhs,(0,p['T']),list(p['w0']),t_eval=t,method='DOP853',rtol=1e-12,atol=1e-12)
    return dict(t=t,omega=s.y.T,I1=p['I1'],I2=p['I2'],I3=p['I3'])

def r_toomre(p):
    G,M1,M2,rp=p['G'],p['M1'],p['Mratio'],p['rp']
    radii=np.linspace(0.2,0.8,p['nring']); P=[]; Vv=[]
    for r in radii:
        for k in range(12):
            th=2*np.pi*k/12; vc=math.sqrt(G*M1/r)
            P.append([r*math.cos(th),r*math.sin(th)]); Vv.append([-vc*math.sin(th),vc*math.cos(th)])
    P=np.array(P); Vv=np.array(Vv); Mt=M1+M2; mu=G*Mt; tpk=p['T']/3
    # Barker's equation for the incoming parabolic branch: D + D^3/3 = t*sqrt(mu/(2 rp^3))
    from scipy.optimize import brentq
    rhs_=tpk*math.sqrt(mu/(2*rp**3)); D=brentq(lambda d:d+d**3/3-rhs_,0,1e3)
    nu=-2*math.atan(D); rr_=rp*(1+D*D); pp=2*rp
    rel=np.array([rr_*math.cos(nu),rr_*math.sin(nu)])
    vrelv=math.sqrt(mu/pp)*np.array([-math.sin(nu),1+math.cos(nu)])
    c1=-M2/Mt*rel; c2=M1/Mt*rel; v1=-M2/Mt*vrelv; v2=M1/Mt*vrelv
    q=P+c1; qv=Vv+v1
    nst=60000; dt=p['T']/nst; out=np.linspace(0,p['T'],p['n']); idx=set(np.round(out/dt).astype(int).tolist())
    eps=0.02; C=[];Q=[];T=[]
    def acc_c(c1,c2):
        d=c2-c1; r=math.sqrt(d@d+eps**2)
        return G*M2*d/r**3, -G*M1*d/r**3
    def acc_q(q,c1,c2):
        d1=c1-q; d2=c2-q
        r1=np.sqrt((d1**2).sum(1)+eps**2)[:,None]; r2=np.sqrt((d2**2).sum(1)+eps**2)[:,None]
        return G*M1*d1/r1**3+G*M2*d2/r2**3
    a1,a2=acc_c(c1,c2); aq=acc_q(q,c1,c2)
    for i in range(nst+1):
        if i in idx: C.append(np.stack([c1,c2]));Q.append(q.copy());T.append(i*dt)
        v1=v1+0.5*dt*a1; v2=v2+0.5*dt*a2; qv=qv+0.5*dt*aq
        c1=c1+dt*v1; c2=c2+dt*v2; q=q+dt*qv
        a1,a2=acc_c(c1,c2); aq=acc_q(q,c1,c2)
        v1=v1+0.5*dt*a1; v2=v2+0.5*dt*a2; qv=qv+0.5*dt*aq
    return dict(t=np.array(T),centres=np.array(C),parts=np.array(Q),G=G,M1=M1,M2=M2,rp=rp)

def r_hohmann(p):
    mu,r1,r2=p['mu'],p['r1'],p['r2']
    e1=math.sqrt(mu/r1)*(math.sqrt(2*r2/(r1+r2))-1); e2=math.sqrt(mu/r2)*(1-math.sqrt(2*r1/(r1+r2)))
    at=0.5*(r1+r2); Tt=math.pi*math.sqrt(at**3/mu); Tc=0.5*2*math.pi*math.sqrt(r2**3/mu)
    x=np.array([r1,0.]); v=np.array([0.,math.sqrt(mu/r1)+e1]); Ttot=Tt+Tc
    nst=200000; dt=Ttot/nst; out=np.linspace(0,Ttot,p['n']); idx=set(np.round(out/dt).astype(int).tolist())
    def acc(x): r=np.linalg.norm(x); return -mu*x/r**3
    a=acc(x); X=[];V=[];T=[]; burned=False; kb=int(round(Tt/dt))
    for i in range(nst+1):
        if i==kb and not burned:
            vh=v/np.linalg.norm(v); v=v+e2*vh; burned=True; a=acc(x)
        if i in idx: X.append(x.copy());V.append(v.copy());T.append(i*dt)
        v=v+0.5*dt*a; x=x+dt*v; a=acc(x); v=v+0.5*dt*a
    return dict(t=np.array(T),pos=np.array(X),vel=np.array(V),mu=mu,r1=r1,r2=r2,dv1=e1,dv2=e2)

def r_logistic(p):
    rs=np.linspace(2.5,4.0,p['nr']); lam=[]
    for r in rs:
        x=0.2
        for _ in range(p['ntrans']): x=r*x*(1-x)
        s=0.0
        for _ in range(p['nkeep']*5):
            x=r*x*(1-x); s+=math.log(max(abs(r*(1-2*x)),1e-300))
        lam.append(s/(p['nkeep']*5))
    orb=[]
    for r in (2.9,3.3,3.9):
        x=0.2
        for _ in range(p['ntrans']): x=r*x*(1-x)
        o=[]
        for _ in range(p['nkeep']): x=r*x*(1-x); o.append(x)
        orb.append(o)
    return dict(r=rs,lyap=np.array(lam),orbit_r=np.array([2.9,3.3,3.9]),orbit=np.array(orb))

def r_sph(p):
    from scipy.spatial import cKDTree
    N,g,rho0,H,W=p['npart'],p['g'],p['rho0'],p['H'],p['W']
    nx=int(round(math.sqrt(N*W/H))); ny=int(math.ceil(N/nx)); dx=W/nx; dy=H/ny
    gx,gy=np.meshgrid((np.arange(nx)+0.5)*dx,(np.arange(ny)+0.5)*dy); P=np.stack([gx.ravel(),gy.ravel()],1)[:N]
    V=np.zeros_like(P); mp=rho0*W*H/N; h=1.3*math.sqrt(dx*dy); c0=10*math.sqrt(2*g*H); B=c0*c0*rho0/7
    sig=10/(7*np.pi*h*h); alpha=0.1
    from scipy.spatial import cKDTree as _K
    _pr=_K(P).query_pairs(2*h,output_type='ndarray'); _r=np.linalg.norm(P[_pr[:,0]]-P[_pr[:,1]],axis=1)/h
    _W=np.where(_r<1,1-1.5*_r**2+0.75*_r**3,0.25*(2-_r)**3)*sig; _rho=np.full(N,sig)
    np.add.at(_rho,_pr[:,0],_W); np.add.at(_rho,_pr[:,1],_W); mp=rho0/_rho.max()
    dt=0.2*h/c0; nst=int(math.ceil(p['T']/dt)); dt=p['T']/nst
    out=np.linspace(0,nst,p['nrec']).round().astype(int); oset={int(s):i for i,s in enumerate(out)}
    X=np.zeros((p['nrec'],N,2)); VV=np.zeros_like(X); KE=np.zeros(p['nrec']); T=np.zeros(p['nrec'])
    def accel(P,V):
        pairs=cKDTree(P).query_pairs(2*h,output_type='ndarray'); i,j=pairs[:,0],pairs[:,1]
        rij=P[i]-P[j]; r=np.linalg.norm(rij,axis=1); q=r/h
        Wq=np.where(q<1,1-1.5*q**2+0.75*q**3,0.25*(2-q)**3)*sig
        rho=np.full(N,mp*sig); np.add.at(rho,i,mp*Wq); np.add.at(rho,j,mp*Wq)
        pr=np.maximum(B*((rho/rho0)**7-1),0.0)
        dW=np.where(q<1,-3*q+2.25*q**2,-0.75*(2-q)**2)*sig/h
        gradW=(dW/np.maximum(r,1e-12))[:,None]*rij
        vij=V[i]-V[j]; vr=(vij*rij).sum(1); rb=0.5*(rho[i]+rho[j])
        Pi=np.where(vr<0,-alpha*c0*h*vr/(rb*(r*r+0.01*h*h)),0.0)
        f=(mp*(pr[i]/rho[i]**2+pr[j]/rho[j]**2+Pi))[:,None]*gradW
        A=np.zeros_like(P); np.add.at(A,i,-f); np.add.at(A,j,f); A[:,1]-=g; return A
    def walls(P,V):
        for ax,lo,hi in ((0,0.0,1.2),(1,0.0,0.8)):
            m=P[:,ax]<lo; P[m,ax]=2*lo-P[m,ax]; V[m,ax]=np.abs(V[m,ax])*0.0
            m=P[:,ax]>hi; P[m,ax]=2*hi-P[m,ax]; V[m,ax]=-np.abs(V[m,ax])*0.0
    for s in range(nst+1):
        if s in oset:
            k=oset[s]; X[k]=P; VV[k]=V; KE[k]=0.5*mp*(V**2).sum(); T[k]=s*dt
        if s==nst: break
        V=V+dt*accel(P,V); P=P+dt*V; walls(P,V)
    return dict(t=T,pos=X,vel=VV,mass_total=np.full(p['nrec'],mp*N),ke=KE,rho0=rho0,g=g)

def r_granular(p):
    from scipy.spatial import cKDTree
    n,r,m,g,kn,e,cols=p['n'],p['radius'],p['mass'],p['g'],p['kn'],p['restitution'],p['cols']
    meff=m/2; ln=math.log(e); gam=-2*ln*math.sqrt(kn*meff)/math.sqrt(math.pi**2+ln**2)
    gamw=-2*ln*math.sqrt(kn*m)/math.sqrt(math.pi**2+ln**2)
    idx=np.arange(n); P=np.stack([0.011+0.022*(idx%cols),0.011+0.022*(idx//cols)],1).astype(float); V=np.zeros_like(P)
    P[:,0]+=np.random.default_rng(p['seed']).uniform(-0.0009,0.0009,n); P[:,0]=np.clip(P[:,0],r,0.6-r)
    tc=math.pi*math.sqrt(meff/kn); dt=tc/25; nst=int(math.ceil(p['T']/dt)); dt=p['T']/nst
    out=np.linspace(0,nst,p['nrec']).round().astype(int); oset={int(s):i for i,s in enumerate(out)}
    X=np.zeros((p['nrec'],n,2)); VV=np.zeros_like(X); E=np.zeros(p['nrec']); T=np.zeros(p['nrec'])
    def force(P,V):
        F=np.zeros_like(P); F[:,1]-=m*g
        pr=cKDTree(P).query_pairs(2*r,output_type='ndarray')
        if len(pr):
            i,j=pr[:,0],pr[:,1]; d=P[i]-P[j]; dist=np.linalg.norm(d,axis=1); nrm=d/dist[:,None]
            ov=2*r-dist; vn=((V[i]-V[j])*nrm).sum(1)
            fn=np.maximum(kn*ov-gam*vn,0.0)[:,None]*nrm
            np.add.at(F,i,fn); np.add.at(F,j,-fn)
        for ax,lo,hi in ((0,0.0,0.6),(1,0.0,None)):
            ov=r-(P[:,ax]-lo); mk=ov>0; F[mk,ax]+=np.maximum(kn*ov[mk]-gamw*V[mk,ax],0)
            if hi is not None:
                ov=r-(hi-P[:,ax]); mk=ov>0; F[mk,ax]-=np.maximum(kn*ov[mk]+gamw*V[mk,ax],0)
        return F
    for s in range(nst+1):
        if s in oset:
            k=oset[s]; X[k]=P; VV[k]=V; E[k]=0.5*m*(V**2).sum()+m*g*P[:,1].sum(); T[k]=s*dt
        if s==nst: break
        V=V+dt*force(P,V)/m; P=P+dt*V
    return dict(t=T,pos=X,vel=VV,energy=E,restitution=e,radius=r,g=g)
