import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Polygon
from sim import *
from sim2 import A_path
NAVY="#1F2D5A";BLUE="#3A78B5";AMB="#E39A12";RED="#C0392B";GRN="#2E8B57";GRY="#6B7280";LG="#EEF1F6"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8.5,"axes.edgecolor":"#444","axes.labelcolor":"#222","text.color":"#111","figure.facecolor":"white","savefig.facecolor":"white"})
OUT="figures/"
def save(fig,name):
    fig.savefig(OUT+name,dpi=300,bbox_inches="tight",pad_inches=0.08);plt.close(fig)
def box(ax,x,y,w,h,txt,fc="white",ec=NAVY,lw=1.3,ls="-",fs=8.5,bold=False,tc="#111",r=0.08):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",fc=fc,ec=ec,lw=lw,ls=ls))
    ax.text(x+w/2,y+h/2,txt,ha="center",va="center",fontsize=fs,fontweight="bold" if bold else "normal",color=tc,linespacing=1.35)
def arr(ax,p,q,ls="-",c=NAVY,lw=1.4,cs="arc3,rad=0",ms=11):
    ax.add_patch(FancyArrowPatch(p,q,arrowstyle="-|>",mutation_scale=ms,lw=lw,color=c,ls=ls,connectionstyle=cs,shrinkA=0,shrinkB=0))
# ---------- Fig 1
def fig1():
    fig,ax=plt.subplots(figsize=(7.4,4.9));ax.set_xlim(0,14.4);ax.set_ylim(-0.6,9.2);ax.axis("off")
    ax.text(7.2,8.95,"Q-Migrate state model",ha="center",fontsize=12,fontweight="bold",color=NAVY)
    box(ax,0.6,7.0,3.6,1.3,"NewInformationEvent\n"+r"$(\Delta Z)$",ec=BLUE,lw=2,fs=9)
    box(ax,6.0,7.0,4.0,1.3,"OperationalEvent\n"+r"$(\Delta X,\ \Delta Q,\ \Delta R)$",ec=AMB,lw=2,fs=9)
    names=[(r"$Z_t$","absolute\nquantum arrival\nforecast"),(r"$X_t$","per-task\nremaining\ndurations"),(r"$R_t$","available\nresources"),(r"$G_t$","precedence\nDAG"),(r"$Q_t$","task\nstatus"),(r"$E_t$","cumulative\nexposure\nindicators")]
    w=2.1;g=0.22;x0=0.25;xs=[]
    for k,(sy,d) in enumerate(names):
        x=x0+k*(w+g);xs.append(x+w/2)
        box(ax,x,3.9,w,2.3,"",fc=LG)
        ax.text(x+w/2,5.6,sy,ha="center",va="center",fontsize=15,fontweight="bold",color=NAVY)
        ax.text(x+w/2,4.55,d,ha="center",va="center",fontsize=7.2,linespacing=1.25)
    arr(ax,(2.4,7.0),(xs[0],6.2),c=BLUE,lw=2)
    for k,xo in ((1,6.9),(2,7.6),(4,9.0)): arr(ax,(xo,7.0),(xs[k],6.2),c=AMB,lw=2)
    fc="#FFF9EC"
    box(ax,0.2,0.55,2.6,1.35,"Time passage\n"+r"$(\Delta t)$",ec=GRY,lw=1.8,fs=9)
    box(ax,3.4,0.55,3.3,1.35,r"$Z_{\mathrm{rem}}(t)=Z_t-t$"+"\nremaining time\nto forecast arrival",fc=fc,ec=GRY,ls="--",fs=8)
    box(ax,7.2,0.55,3.5,1.35,r"$M_i(t)=Z_{\mathrm{rem}}(t)-Y_i-X_i(t)$"+"\nmargin of task $i$",fc=fc,ec=GRY,ls="--",fs=7.8)
    box(ax,11.15,1.15,3.2,0.85,r"$P_i(t)=\max(0,\,M_{\mathrm{safe}}-M_i(t))$"+"\nearly warning",fc=fc,ec=GRY,ls="--",fs=6.7)
    box(ax,11.15,0.1,3.2,0.85,r"$V_i(t)=\max(0,\,-M_i(t))$"+"\nmissed deadline",fc=fc,ec=RED,ls="--",fs=6.7)
    arr(ax,(2.8,1.22),(3.4,1.22),ls="--",c=GRY)
    arr(ax,(6.7,1.22),(7.2,1.22),ls="--",c=GRY)
    arr(ax,(10.7,1.4),(11.15,1.6),ls="--",c=GRY);arr(ax,(10.7,1.0),(11.15,0.55),ls="--",c=GRY)
    arr(ax,(xs[0],3.9),(4.6,1.9),ls="--",c=GRY,cs="arc3,rad=0.15")
    arr(ax,(xs[1],3.9),(8.8,1.9),ls="--",c=GRY,cs="arc3,rad=-0.1")
    ax.text(0.2,3.35,r"time passage reduces $Z_{\mathrm{rem}}$ without changing $Z_t$",fontsize=7.5,color=GRY,style="italic",va="center")
    ax.plot([7.6,8.2],[-0.35,-0.35],c=NAVY,lw=1.8);ax.text(8.3,-0.35,"direct dependency",fontsize=7,va="center")
    ax.plot([10.8,11.4],[-0.35,-0.35],c=GRY,lw=1.4,ls="--");ax.text(11.5,-0.35,"derived quantity",fontsize=7,va="center")
    save(fig,"Figure_01_System_Model.png")
# ---------- Fig 2
def fig2():
    fig,ax=plt.subplots(figsize=(7.2,6.2));ax.set_xlim(0,14.4);ax.set_ylim(0,12.4);ax.axis("off")
    ax.text(7.2,12.15,"Q-Migrate scheduling architecture: path A versus path B",ha="center",fontsize=11.5,fontweight="bold",color=NAVY)
    box(ax,3.4,10.6,7.6,0.95,"Event at $t=10$ (e.g., C1 delayed by +4)",fc=LG,bold=True,fs=9)
    ax.text(3.4,9.75,"A: No rescheduling",fontsize=10.5,fontweight="bold",color=BLUE,ha="center")
    ax.text(11.0,9.75,"B: Rescheduling with reservations",fontsize=9,fontweight="bold",color=AMB,ha="center")
    arr(ax,(5.4,10.6),(3.4,10.12));arr(ax,(9.0,10.6),(11.0,10.12))
    colA=[("apply_delay_no_reschedule(\nstate, base_sched, graph, target_id)",8.55,1.15),("Keep original starts; shift only descendants\nand resource-conflicting tasks",6.95,1.15),("Verify DAG precedence + capacity",5.65,0.75),("schedule_A",4.45,0.65)]
    colB=[("Extract RUNNING tasks as reservations\n$R_j=(s_j,\\,e_j,\\,u_j)$",8.55,1.15),("Build sub-problem from\nPENDING/READY tasks only",7.05,1.05),("schedule_with_reservations(\nsub_state, sub_graph, req, reservations)",5.55,1.15),("Merge with frozen RUNNING tasks",4.55,0.7),("schedule_B",3.45,0.65)]
    def col(items,x,w,c):
        for k,(t,y,h) in enumerate(items):
            box(ax,x,y,w,h,t,fc="white",ec=c,lw=1.7,fs=7.6,bold=(t.startswith("schedule_") and "(" not in t))
            if k>0:
                py=items[k-1][1];arr(ax,(x+w/2,py),(x+w/2,y+h),c=c,lw=1.3,ms=9)
    col(colA,0.3,6.2,BLUE);col(colB,7.9,6.2,AMB)
    box(ax,2.6,1.25,9.2,1.15,"Compare: makespan, missed tasks, pressure,\nviolation, $S_{\\mathrm{order}}$, $S_{\\mathrm{absolute}}$, $D_{\\mathrm{start}}$",fc=LG,bold=True,fs=8.6,ec=NAVY)
    arr(ax,(3.4,4.45),(5.0,2.4),c=BLUE,lw=1.5);arr(ax,(11.0,3.45),(9.4,2.4),c=AMB,lw=1.5)
    ax.text(7.2,0.5,"both paths converge to a common comparison block",ha="center",fontsize=8,style="italic",color=GRY)
    save(fig,"Figure_02_Architecture.png")
# ---------- DAG layout
EDGES=[("A1","B1"),("A1","B2"),("B1","C2"),("A2","D1"),("C1","E1"),("D2","F1"),("E1","G1"),("F1","G1"),("G1","H2"),("G2","H1"),("H1","I2"),("H2","J2"),("I2","J2")]
POS={"A1":(0,9.2),"A2":(0,7.1),"B1":(1,9.7),"B2":(1,8.6),"C2":(2,9.7),"D1":(1,7.1),"C1":(0,5.5),"E1":(1,5.5),"G1":(2,4.9),"H2":(3,4.9),"J2":(4,3.7),
"D2":(0,4.3),"F1":(1,4.3),"G2":(0,2.8),"H1":(1,2.8),"I2":(2,2.8),"E2":(0,1.2),"F2":(1,1.2),"I1":(2,1.2),"J1":(3,1.2)}
TD={t[0]:t for t in T}
XS=1.45
def dag(ax,critical=False):
    ax.set_xlim(-0.8,4*XS+0.8);ax.set_ylim(0.3,10.7);ax.axis("off")
    W,H=0.95,0.62
    crit=["C1","E1","G1","H2","J2"];ce=set(zip(crit[:-1],crit[1:]));alt=[("G2","H1"),("H1","I2"),("I2","J2")]
    for a,b in EDGES:
        (x1,y1),(x2,y2)=[(POS[a][0]*XS,POS[a][1]),(POS[b][0]*XS,POS[b][1])]
        p=(x1+W/2,y1);q=(x2-W/2,y2)
        if critical and (a,b) in ce: arr(ax,p,q,c=NAVY,lw=3.2,ms=15)
        elif critical and (a,b) in alt: arr(ax,p,q,c=AMB,lw=2.0,ls="--",ms=11)
        else: arr(ax,p,q,c="#9AA3B2" if critical else "#333",lw=1.2 if critical else 1.4,ms=9)
    for k,(x,y) in POS.items():
        x=x*XS;t=TD[k];res=t[3]
        if critical:
            if k in crit: fc,ec,tc,lw=NAVY,NAVY,"white",1.5
            elif k in ("G2","H1","I2"): fc,ec,tc,lw="#FFF3DC",AMB,"#111",1.6
            else: fc,ec,tc,lw="#F4F5F8","#B8BEC9","#7B8494",1.0
        else:
            fc,ec,tc,lw=("#E3EEF9" if res==1 else "#FDEBC8"),(BLUE if res==1 else AMB),"#111",1.5
        ax.add_patch(FancyBboxPatch((x-W/2,y-H/2),W,H,boxstyle="round,pad=0,rounding_size=0.12",fc=fc,ec=ec,lw=lw))
        ax.text(x,y+0.1,k,ha="center",va="center",fontsize=10.5,fontweight="bold",color=tc)
        ax.text(x,y-0.17,f"X={t[2]}  Y={t[1]}",ha="center",va="center",fontsize=6.3,color=tc if critical and k in crit else "#444")
def fig3():
    fig,ax=plt.subplots(figsize=(7.0,5.4));dag(ax)
    ax.set_title("Reference DAG (20 tasks)",fontsize=11.5,fontweight="bold",color=NAVY)
    ax.add_patch(FancyBboxPatch((1.7,0.45),2.9,1.3,boxstyle="round,pad=0,rounding_size=0.1",fc="none",ec="none"))
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(fc="#E3EEF9",ec=BLUE,label="1 resource unit"),Patch(fc="#FDEBC8",ec=AMB,label="2 resource units")],loc="upper right",bbox_to_anchor=(1.0,0.97),fontsize=8,frameon=True,title="X: duration, Y: data lifetime (months)",title_fontsize=7.5)
    ax.text(-0.45,0.55,"tasks without precedence constraints (E2, F2, I1, J1)",fontsize=7.5,color=GRY,style="italic")
    save(fig,"Figure_03_Reference_DAG.png")
def fig7():
    fig,ax=plt.subplots(figsize=(7.0,5.4));dag(ax,True)
    ax.set_title(r"Critical path: C1 $\rightarrow$ E1 $\rightarrow$ G1 $\rightarrow$ H2 $\rightarrow$ J2",fontsize=11.5,fontweight="bold",color=NAVY)
    ax.plot([],[],c=NAVY,lw=3.2,label="critical path (binds makespan)");ax.plot([],[],c=AMB,lw=2,ls="--",label=r"alternative branch G2$\rightarrow$H1$\rightarrow$I2$\rightarrow$J2 (does not bind)")
    ax.legend(loc="upper center",bbox_to_anchor=(0.5,0.02),fontsize=7.8,frameon=True,ncol=1)
    save(fig,"Figure_07_Critical_Path.png")
# ---------- Fig 4 Gantt
def fig4():
    sB,eB,Y=run(delay=("C1",4));sA,eA,_,s0,e0=A_path()
    assert sA==sB and eA==eB
    order=sorted(sB,key=lambda k:(sB[k],k));Z=96
    fig,ax=plt.subplots(figsize=(7.2,5.6))
    for r,k in enumerate(order):
        res=TD[k][3];y=len(order)-1-r
        miss=Z-eB[k]-Y[k]<0
        ax.barh(y,eB[k]-sB[k],left=sB[k],height=0.62,color=BLUE if res==1 else AMB,edgecolor=RED if miss else "#222",lw=2.2 if miss else 0.8,hatch="//" if k=="C1" else None,alpha=0.9,zorder=3)
        ax.text(sB[k]+(eB[k]-sB[k])/2,y,k,ha="center",va="center",fontsize=7,color="white" if res==1 else "#111",fontweight="bold",zorder=4)
        d=Z-Y[k]
        if d<=62: ax.scatter([d],[y],marker="D",s=26,c="white",edgecolor="#111",lw=1,zorder=5)
    ax.set_yticks(range(len(order)));ax.set_yticklabels(order[::-1],fontsize=8)
    ax.set_xlim(0,62);ax.set_xticks(range(0,63,4));ax.set_xlabel("time (months)")
    ax.grid(axis="x",color="#D6DAE2",lw=0.8,zorder=0);ax.set_axisbelow(True)
    ax.axvline(10,c=GRY,ls="--",lw=1.2,zorder=2);ax.text(10.4,19.9,"event, $t=10$:\nC1 +4",fontsize=7.5,va="top",color="#333")
    ax.axvline(43,c=RED,ls="-",lw=1.4,zorder=2);ax.text(43.5,0.3,"makespan = 43",fontsize=8,color=RED,fontweight="bold")
    ax.set_ylim(-0.7,len(order)-0.2)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    ax.legend(handles=[Patch(fc=BLUE,ec="#222",label="1 resource unit"),Patch(fc=AMB,ec="#222",label="2 resource units"),Patch(fc=BLUE,ec="#222",hatch="//",label="C1 (delayed, $X_{rem}=6$)"),Patch(fc="white",ec=RED,lw=2,label="missed deadline (J2)"),Line2D([],[],marker="D",ls="",mfc="white",mec="#111",label=r"deadline $D_i=Z-Y_i$ (if $\leq 62$)")],loc="lower left",bbox_to_anchor=(0.01,0.06),fontsize=7.8,frameon=True)
    ax.set_title("D-006-R: scenarios A and B superimpose exactly (CAPACITY = 3, makespan = 43)",fontsize=10.5,fontweight="bold",color=NAVY)
    for s in ("top","right"):ax.spines[s].set_visible(False)
    save(fig,"Figure_04_Gantt_D006R.png")
# ---------- Fig 5
def fig5():
    sA,eA,Y,_,_=A_path(ymul=2,cap=2);sB,eB,_=run(ymul=2,cap=2,delay=("C1",4))
    R={t[0]:t[3] for t in T}
    fig,(a1,a2)=plt.subplots(2,1,figsize=(7.4,5.4),gridspec_kw=dict(height_ratios=[1,3.1],hspace=0.45))
    import matplotlib.cm as cm
    pal=plt.colormaps["tab20"];names=[k for k in sB]
    col={k:pal(i%20) for i,k in enumerate(sorted(names))}
    # panel A: F2 bars
    a1.set_xlim(17.6,49.4);a1.set_ylim(0,2.2);a1.set_yticks([0.55,1.55]);a1.set_yticklabels(["B","A"],fontsize=9,fontweight="bold")
    a1.barh(1.55,4,left=20,height=0.7,color=GRN,edgecolor="#111",lw=1);a1.text(22,1.55,"F2 [20, 24]",ha="center",va="center",color="white",fontsize=8.5,fontweight="bold")
    a1.text(24.6,1.55,r"$M_{\mathrm{final}}=+8$ (met)",va="center",fontsize=8.5,color=GRN,fontweight="bold")
    a1.barh(0.55,4,left=45,height=0.7,color=RED,edgecolor="#111",lw=1);a1.text(47,0.55,"F2 [45, 49]",ha="center",va="center",color="white",fontsize=8.5,fontweight="bold")
    a1.text(44.6,0.55,r"$M_{\mathrm{final}}=-17$ (missed)",va="center",ha="right",fontsize=8.5,color=RED,fontweight="bold")
    a1.set_title("Start of F2 in scenario A and scenario B (CAPACITY = 2, Y×2)",fontsize=9.5,fontweight="bold",color=NAVY,loc="left")
    a1.set_xticks(list(range(18,50,4))+[49]);a1.tick_params(labelbottom=False);a1.grid(axis="x",color="#E1E4EA");a1.set_axisbelow(True)
    for s in("top","right"):a1.spines[s].set_visible(False)
    # panel B: stacked occupancy
    for t in range(18,49):
        base=0
        occ=sorted([i for i in sB if sB[i]<=t<eB[i]],key=lambda k:(-R[k],k))
        for i in occ:
            h=R[i];a2.bar(t+0.5,h,bottom=base,width=0.92,color=col[i] if i!="F2" else RED,edgecolor="white",lw=0.6)
            a2.text(t+0.5,base+h/2,i,ha="center",va="center",fontsize=5.6 if h==1 else 6.4,color="#111" if i!="F2" else "white",rotation=90 if h==1 else 90,fontweight="bold")
            base+=h
    a2.set_xlim(17.6,49.4);a2.set_ylim(0,2.55);a2.set_yticks([0,1,2]);a2.set_yticklabels(["0/2","1/2","2/2"])
    a2.set_ylabel("units in use (capacity 2)");a2.set_xlabel("time (months)");a2.set_xticks(range(18,50,4)+[49] if False else list(range(18,50,4))+[49])
    a2.axhline(2,c="#444",lw=0.8,ls=":")
    a2.add_patch(Rectangle((18,2.12),27,0.3,fc="#FFF2CC",ec=AMB,lw=1.2,ls="--",clip_on=False))
    a2.text(31.5,2.27,"F2 waits: no 2-unit window in [18, 45): 19 months at 2/2, 8 at 1/2",ha="center",va="center",fontsize=7.6,fontweight="bold")
    a2.add_patch(Rectangle((45,2.12),4,0.3,fc="#FADBD8",ec=RED,lw=1.2,clip_on=False));a2.text(47,2.27,"F2 runs",ha="center",va="center",fontsize=7.8,fontweight="bold",color=RED)
    a2.set_title("Resource occupancy in scenario B from t = 18 to t = 49 (one bar per month)",fontsize=9.5,fontweight="bold",color=NAVY,loc="left",pad=22)
    a2.grid(axis="y",color="#E1E4EA");a2.set_axisbelow(True)
    for s in("top","right"):a2.spines[s].set_visible(False)
    save(fig,"Figure_05_Resource_Trace_D010.png")
# ---------- Fig 6
def fig6():
    exps=["D-006-R","D-007","D-008","D-009","D-010"]
    data={"Missed tasks (count)":([1,1,1,6,6],[1,1,1,6,7]),"Cumulative safety-margin pressure":([323,297,630,3478,4752],[323,297,630,3478,4582]),"Cumulative feasibility violation":([77,63,249,2518,3345],[77,63,249,2518,3023])}
    fig,axs=plt.subplots(3,1,figsize=(7.2,6.6),sharex=True);import numpy as np
    x=np.arange(5);w=0.36
    for ax,(t,(a,b)) in zip(axs,data.items()):
        ba=ax.bar(x-w/2,a,w,color="#9DBFE0",edgecolor="#223",lw=0.9,label="A: no rescheduling",zorder=3)
        bb=ax.bar(x+w/2,b,w,color=AMB,edgecolor="#223",lw=0.9,label="B: rescheduling with reservations",zorder=3)
        for bars,v in ((ba,a),(bb,b)):
            for r,val in zip(bars,v):ax.text(r.get_x()+r.get_width()/2,val+max(v+[1])*0.025,f"{val:,}".replace(",",""),ha="center",va="bottom",fontsize=8,fontweight="bold")
        ax.axvline(3.5,c=GRY,ls="--",lw=1.2);ax.text(3.45,max(a+b)*1.33,"CAPACITY 3 → 2",fontsize=7.5,color=GRY,va="top",ha="right")
        ax.set_ylim(0,max(a+b)*1.36);ax.set_title(t,loc="left",fontsize=9.5,fontweight="bold",color=NAVY)
        ax.grid(axis="y",color="#E1E4EA",zorder=0)
        for s in("top","right"):ax.spines[s].set_visible(False)
    axs[0].legend(loc="upper left",fontsize=8,frameon=True,ncol=2)
    axs[2].set_xticks(x);axs[2].set_xticklabels(exps,fontsize=9)
    fig.suptitle("Cross-experiment comparison (5 experiments)",fontsize=11.5,fontweight="bold",color=NAVY,y=0.995)
    fig.tight_layout();save(fig,"Figure_06_Cross_Experiment.png")
for f in (fig1,fig2,fig3,fig4,fig5,fig6,fig7):f()
print("ok")
