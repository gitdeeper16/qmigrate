import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
from matplotlib.patches import Rectangle, FancyBboxPatch
rng=np.random.default_rng(20261207)
fig=plt.figure(figsize=(8.27,11.69));fig.patch.set_facecolor("#FBF9F4")
ax=fig.add_axes([0,0,1,1]);ax.set_xlim(0,8.27);ax.set_ylim(0,11.69);ax.axis("off")
# fine time grid
for x in np.arange(0.4,8.27,0.4):ax.plot([x,x],[0,11.69],c="#E9E5DA",lw=0.35,zorder=0)
for y in np.arange(0.4,11.69,0.4):ax.plot([0,8.27],[y,y],c="#EFEBE1",lw=0.3,zorder=0)
# ghost gantt bars at top and bottom margins
for band,(y0,y1) in enumerate([(10.95,11.55),(0.15,0.75)]):
    for r in range(4):
        y=y0+r*(y1-y0)/4;x=rng.uniform(0.3,3);
        while x<8:
            w=rng.uniform(0.4,1.3)
            ax.add_patch(Rectangle((x,y),min(w,8.0-x),0.09,fc="#C9D6E8" if rng.random()<0.7 else "#F0D9A8",ec="none",alpha=0.55))
            x+=w+rng.uniform(0.1,0.7)
# ghost DAG motif in left and right margins
def dagmotif(x0,y0):
    pts=[(x0,y0),(x0+0.45,y0+0.3),(x0+0.45,y0-0.3),(x0+0.95,y0)]
    for a,b in [(0,1),(0,2),(1,3),(2,3)]:ax.plot([pts[a][0],pts[b][0]],[pts[a][1],pts[b][1]],c="#C9D6E8",lw=1.0,zorder=1)
    for p in pts:ax.add_patch(plt.Circle(p,0.05,fc="#FBF9F4",ec="#B7C6DD",lw=1.0,zorder=2))
for y in (2.0,4.2,6.4,8.6):dagmotif(0.08,y) 
for y in (3.1,5.3,7.5,9.7):dagmotif(7.2,y)
# frame
ax.add_patch(Rectangle((0.3,0.3),7.67,11.09,fc="none",ec="#9FB3D1",lw=0.8))
ax.add_patch(Rectangle((0.34,0.34),7.59,11.01,fc="none",ec="#D7C79B",lw=0.4))
fig.savefig("bg.png",dpi=110);print("ok")
