"Reproduce global and local MCA plots without Benzécri correction. English plots are the default; set FIBERQUANT_PLOT_LANGUAGE to zh or both for optional Chinese output."
from pathlib import Path
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd, numpy as np, os
from matplotlib.patches import Ellipse
from matplotlib.font_manager import FontProperties
try:
    from adjustText import adjust_text; HAS_ADJUST=True
except Exception:
    HAS_ADJUST=False

INPUT_DIR = str(Path(__file__).resolve().parent / "data")
OUTPUT_DIR = str(Path(__file__).resolve().parent / "outputs" / "raw_mca")
os.makedirs(OUTPUT_DIR, exist_ok=True)
DATA = os.path.join(INPUT_DIR, "coded_features.xlsx")
if not os.path.exists(DATA):
    raise FileNotFoundError(f"Input workbook not found: {DATA}")

def _font(sz):
    for f in ["C:/Windows/Fonts/simhei.ttf","C:/Windows/Fonts/msyh.ttc",
              "/System/Library/Fonts/PingFang.ttc",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]:
        if os.path.exists(f): return FontProperties(fname=f, size=sz)
    return FontProperties(family="SimHei", size=sz)
plt.rcParams['axes.unicode_minus']=False

CAT_EN = {'韧皮麻类':'Bast (hemp/ramie)','桑檀皮类':'Mulberry/Pteroceltis','瑞香皮类':'Daphne bark',
          '藤皮类':'Vine bark','竹类':'Bamboo','草类':'Grass','叶麻类和籽毛类':'Leaf-fiber & seed-hair','木浆':'Wood pulp'}
LATIN = {'苎麻':'Boehmeria nivea','大麻':'Cannabis sativa','亚麻':'Linum usitatissimum',
 '大麻槿（红麻）':'Hibiscus cannabinus','黄麻':'Corchorus capsularis','木芙蓉':'Hibiscus mutabilis',
 '构':'Broussonetia papyrifera','楮':'Broussonetia kazinoki','桑':'Morus alba','青檀':'Pteroceltis tatarinowii',
 '结香（三桠）':'Edgeworthia chrysantha','滇结香':'Edgeworthia gardneri','土沉香':'Aquilaria sinensis',
 '澜沧荛花':'Wikstroemia delavayi','披针叶荛花（菲律宾荛花）':'Wikstroemia lanceolata','雁皮（日本雁皮）':'Wikstroemia sikokiana',
 '白瑞香（辣构）':'Daphne papyracea','长瓣瑞香':'Daphne longilobata','狼毒':'Stellera chamaejasme',
 '紫藤':'Wisteria sinensis','葛藤':'Pueraria montana','毛竹':'Phyllostachys edulis','苦竹':'Pleioblastus amarus','慈竹':'Bambusa emeiensis',
 '稻草':'Oryza sativa','麦草':'Triticum aestivum','龙须草（拟金茅）':'Eulaliopsis binata','芦苇':'Phragmites australis',
 '蕉麻（马尼拉麻）':'Musa textilis','凤梨':'Ananas comosus','棉':'Gossypium sp.','杨木':'Populus sp.','桉木':'Eucalyptus sp.'}


def auto_offsets(F, d1, d2, dist=14):
    "Offset labels away from the nearest neighboring point; return (dx, dy, alignment) tuples."
    import numpy as _np, math as _m
    pts=_np.column_stack([F[:,d1],F[:,d2]])
    n=len(pts); out=[]
    for i in range(n):
        dd=_np.hypot(pts[:,0]-pts[i,0],pts[:,1]-pts[i,1]); dd[i]=1e9
        # Separate coincident points using the next nonzero neighbor or alternating offsets.
        j=int(dd.argmin())
        ddx=pts[i,0]-pts[j,0]; ddy=pts[i,1]-pts[j,1]
        if abs(ddx)<1e-9 and abs(ddy)<1e-9:
            # For coincident points, alternate label directions by row order.
            ang=90 if (i%2==0) else -90
        else:
            ang=_m.degrees(_m.atan2(ddy,ddx))
        rad=_m.radians(ang)
        dx=dist*_m.cos(rad); dy=dist*_m.sin(rad)
        ha='left' if dx>=0 else 'right'
        out.append((dx,dy,ha))
    return out

def mca(M, var_threshold=None):
    kept=[c for c in M.columns if (var_threshold is None or M[c].var()>=var_threshold)]
    Z=pd.get_dummies(M[kept].astype(str),prefix_sep='='); J=len(kept)
    P=Z.values/Z.values.sum(); r=P.sum(1); c=P.sum(0)
    Dr=np.diag(1/np.sqrt(r)); Dc=np.diag(1/np.sqrt(c)); S=Dr@(P-np.outer(r,c))@Dc
    U,sig,Vt=np.linalg.svd(S,full_matrices=False); ev=sig**2; F=Dr@U*sig
    # Do not apply the Benzécri correction; report raw MCA inertia.
    bp=ev/ev.sum()*100
    return F, bp, np.arange(len(ev))

def ellipse(x,y,ax,color,alpha=0.10):
    if len(x)<3: return
    cov=np.cov(x,y); va,ve=np.linalg.eigh(cov); o=va.argsort()[::-1]; va,ve=va[o],ve[:,o]
    ang=np.degrees(np.arctan2(ve[1,0],ve[0,0]))
    ax.add_patch(Ellipse((x.mean(),y.mean()),2*np.sqrt(max(va[0],0)*5.991),2*np.sqrt(max(va[1],0)*5.991),
                 angle=ang,facecolor=color,alpha=alpha,edgecolor=color,lw=1.2,ls='--'))

def adjust(texts):
    # Use label offsets without leader lines.
    if HAS_ADJUST:
        adjust_text(texts,expand_points=(2.2,2.4),expand_text=(1.5,1.7),
                    force_text=(0.8,1.1),force_points=(0.5,0.8),
                    only_move={'points':'', 'text':'xy'})

df=pd.read_excel(DATA)
FEAT=[c for c in df.columns if c not in ['纤维类别','纤维名称']]
PAL={'韧皮麻类':'#C0392B','桑檀皮类':'#2E86C1','瑞香皮类':'#27AE60','藤皮类':'#8E44AD','竹类':'#D68910','草类':'#16A085','叶麻类和籽毛类':'#E67E22','木浆':'#566573'}
MK={'韧皮麻类':'o','桑檀皮类':'s','瑞香皮类':'D','藤皮类':'^','竹类':'v','草类':'P','叶麻类和籽毛类':'*','木浆':'X'}

def level1(lang):
    F,bp,keep=mca(df[FEAT], var_threshold=0.10)
    cats=df['纤维类别'].ffill().values; raw=df['纤维名称'].values
    d1,d2=keep[0],keep[1]
    figsize=(14,9) if lang=='en' else (12.5,9.5)
    fig,ax=plt.subplots(figsize=figsize,dpi=200); fig.patch.set_facecolor('white'); ax.set_facecolor('white')
    order=list(dict.fromkeys(cats))
    for ct in order:
        m=cats==ct; lbl=ct if lang=='zh' else CAT_EN[ct]
        ax.scatter(F[m,d1],F[m,d2],c=PAL[ct],marker=MK[ct],s=90,edgecolors='white',lw=0.5,label=lbl,zorder=3)
        ellipse(F[m,d1],F[m,d2],ax,PAL[ct],0.08)
    if lang=='zh':
        offs=auto_offsets(F,d1,d2,dist=15)
        for i in range(len(raw)):
            dx,dy,ha=offs[i]
            ax.annotate(raw[i].split('（')[0],(F[i,d1],F[i,d2]),xytext=(dx,dy),textcoords='offset points',
                        fontproperties=_font(8.5),color=PAL[cats[i]],ha=ha,va='center',zorder=6)
        leg=ax.legend(prop=_font(10),loc='best',ncol=2,framealpha=0.95); leg.set_title('纤维类别',prop=_font(10))
    else:
        idx_sorted=[i for ct in order for i in range(len(raw)) if cats[i]==ct]
        num={i:k+1 for k,i in enumerate(idx_sorted)}
        offs=auto_offsets(F,d1,d2,dist=11)
        for i in range(len(raw)):
            dx,dy,ha=offs[i]
            ax.annotate(str(num[i]),(F[i,d1],F[i,d2]),xytext=(dx,dy),textcoords='offset points',
                        fontsize=9,fontweight='bold',color=PAL[cats[i]],ha=ha,va='center',zorder=6)
        leg=ax.legend(loc='upper left',title='Fiber category',ncol=2,framealpha=0.95,fontsize=9)
        lines='\n'.join(f"{num[i]}. {LATIN[raw[i]]}" for i in idx_sorted)
        ax.text(1.02,0.99,lines,transform=ax.transAxes,va='top',ha='left',fontsize=8.5,fontstyle='italic',
                bbox=dict(boxstyle='round,pad=0.5',facecolor='#fafafa',edgecolor='#ccc'))
    ax.axhline(0,color='#d0d0d0',lw=0.6); ax.axvline(0,color='#d0d0d0',lw=0.6)
    for sp in ['top','right']: ax.spines[sp].set_visible(False)
    for sp in ['bottom','left']: ax.spines[sp].set_linewidth(1.0); ax.spines[sp].set_color('#444')
    ax.set_xlabel(f'Dim1 ({bp[0]:.1f}%)',fontsize=13,fontweight='bold')
    ax.set_ylabel(f'Dim2 ({bp[1]:.1f}%)',fontsize=13,fontweight='bold')
    plt.tight_layout()
    base='Fig_Level1_ZH' if lang=='zh' else 'Fig_Level1_EN'
    for ext in ('png','tiff'):
        p=os.path.join(OUTPUT_DIR,base+'.'+ext); fig.savefig(p,dpi=300,bbox_inches='tight',facecolor='white'); print('Saved:',p)
    plt.close(fig)

def level2(lang):
    target=['毛竹','苦竹','慈竹','稻草','麦草','龙须草（拟金茅）','芦苇','杨木','桉木']
    sub=df[df['纤维名称'].isin(target)].copy().reset_index(drop=True)
    tab={'毛竹':[1,1,0,1],'苦竹':[1,1,0,0],'慈竹':[0,1,0,0],'稻草':[0,0,0,1],'麦草':[0,0,0,1],
         '龙须草（拟金茅）':[0,0,0,1],'芦苇':[0,0,0,1],'杨木':[0,0,1,0],'桉木':[0,0,1,0]}
    E=pd.DataFrame([tab[n] for n in sub['纤维名称']],columns=['石细胞','网壁细胞','木射线','表皮细胞'])
    M=pd.concat([sub[FEAT].reset_index(drop=True),E],axis=1)
    F,bp,keep=mca(M, var_threshold=None)
    cats=sub['纤维类别'].ffill().values; raw=sub['纤维名称'].values
    d1,d2=keep[0],keep[1]
    col={'竹类':'#C0392B','草类':'#27AE60','木浆':'#2C3E50'}; mk={'竹类':'s','草类':'o','木浆':'^'}
    ce={'竹类':'Bamboo','草类':'Grass','木浆':'Wood pulp'}
    fig,ax=plt.subplots(figsize=(11,9),dpi=200); fig.patch.set_facecolor('white'); ax.set_facecolor('white')
    for ct in ['竹类','草类','木浆']:
        m=cats==ct; lbl=ct if lang=='zh' else ce[ct]
        ax.scatter(F[m,d1],F[m,d2],c=col[ct],marker=mk[ct],s=110,edgecolors='white',lw=0.6,label=lbl,zorder=3)
        ellipse(F[m,d1],F[m,d2],ax,col[ct],0.10)
    offs=auto_offsets(F,d1,d2,dist=16)
    for i in range(len(raw)):
        dx,dy,ha=offs[i]
        if lang=='zh':
            ax.annotate(raw[i].split('（')[0],(F[i,d1],F[i,d2]),xytext=(dx,dy),textcoords='offset points',
                        fontproperties=_font(11),color=col[cats[i]],ha=ha,va='center',zorder=6)
        else:
            ax.annotate(LATIN[raw[i]],(F[i,d1],F[i,d2]),xytext=(dx,dy),textcoords='offset points',
                        fontsize=11,fontstyle='italic',color=col[cats[i]],ha=ha,va='center',zorder=6)
    ax.axhline(0,color='#d0d0d0',lw=0.6); ax.axvline(0,color='#d0d0d0',lw=0.6)
    for sp in ['top','right']: ax.spines[sp].set_visible(False)
    for sp in ['bottom','left']: ax.spines[sp].set_linewidth(1.0); ax.spines[sp].set_color('#444')
    ax.set_xlabel(f'Dim1 ({bp[0]:.1f}%)',fontsize=13,fontweight='bold')
    ax.set_ylabel(f'Dim2 ({bp[1]:.1f}%)',fontsize=13,fontweight='bold')
    # Keep plot interiors untitled; inertia summaries belong in the paper captions.
    leg=ax.legend(prop=_font(11) if lang=='zh' else None,loc='lower left',framealpha=0.95,
                  title=('纤维类别' if lang=='zh' else 'Fiber category'))
    if lang=='zh': leg.set_title('纤维类别',prop=_font(11))
    plt.tight_layout()
    base='Fig_Level2_ZH' if lang=='zh' else 'Fig_Level2_EN'
    for ext in ('png','tiff'):
        p=os.path.join(OUTPUT_DIR,base+'.'+ext); fig.savefig(p,dpi=300,bbox_inches='tight',facecolor='white'); print('Saved:',p)
    plt.close(fig)

PLOT_LANGUAGES = ['zh', 'en'] if os.environ.get('FIBERQUANT_PLOT_LANGUAGE', 'en') == 'both' else [os.environ.get('FIBERQUANT_PLOT_LANGUAGE', 'en')]
if any(value not in ('en', 'zh') for value in PLOT_LANGUAGES):
    raise ValueError('FIBERQUANT_PLOT_LANGUAGE must be en, zh or both.')

for L in PLOT_LANGUAGES:
    level1(L); level2(L)
print('Completed.')
