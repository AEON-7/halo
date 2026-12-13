import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
C11,C12,C44=168.4,121.4,75.4
C=np.zeros((6,6)); C[:3,:3]=C12; np.fill_diagonal(C[:3,:3],C11); C[3,3]=C[4,4]=C[5,5]=C44
S=np.linalg.inv(C); S11,S12,S44=S[0,0],S[0,1],S[3,3]
BV=(C11+2*C12)/3; GV=(C11-C12+3*C44)/5; BR=1/(3*S11+6*S12); GR=5/(4*S11-4*S12+3*S44)*1.1
BH=(BV+BR)/2; GH=(GV+GR)/2; E=9*BH*GH/(3*BH+GH); nu=(3*BH-2*GH)/(2*(3*BH+GH))
def Ed(h): l=np.array(h,float)/np.linalg.norm(h); J=l[0]**2*l[1]**2+l[1]**2*l[2]**2+l[2]**2*l[0]**2; return 1/(S11-2*(S11-S12-S44/2)*J)
th=np.linspace(0,2*np.pi,361); plt.polar(th,[Ed([np.cos(x),np.sin(x),0]) for x in th]); plt.savefig("figure.png")
print("RESULT: "+json.dumps(dict(B_voigt=BV,B_reuss=BR,G_voigt=GV,G_reuss=GR,B_hill=BH,G_hill=GH,E_hill=E,poisson_hill=nu,zener_A=2*C44/(C11-C12),universal_AU=5*GV/GR+BV/BR-6,E_100=Ed([1,0,0]),E_110=Ed([1,1,0]),E_111=Ed([1,1,1]))))
