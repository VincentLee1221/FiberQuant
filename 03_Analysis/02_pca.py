"Reproduce the paper PCA plot. English plots are the default; set FIBERQUANT_PLOT_LANGUAGE to zh or both for optional Chinese output."
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd, numpy as np, os
from matplotlib.patches import Ellipse
from matplotlib.font_manager import FontProperties
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
try:
    from adjustText import adjust_text
    HAS_ADJUST=True
except Exception:
    HAS_ADJUST=False

INPUT_DIR = str(Path(__file__).resolve().parent / "data")
OUTPUT_DIR = str(Path(__file__).resolve().parent / "outputs" / "figures")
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
plt.rcParams['axes.unicode_minus'] = False

df = pd.read_excel(DATA)
feature_cols = [c for c in df.columns if c not in ['纤维类别','纤维名称']]
names = df['纤维名称'].values
categories = df['纤维类别'].values
X = df[feature_cols].values

X_scaled = StandardScaler().fit_transform(X)
pca = PCA(n_components=3).fit(X_scaled)
coords = pca.transform(X_scaled)
var = pca.explained_variance_ratio_*100
print(f"PCA: PC1={var[0]:.1f}%  PC2={var[1]:.1f}%  cumulative PC1+PC2={var[0]+var[1]:.1f}%")

unique_cats = list(dict.fromkeys(categories))
color_palette = {'韧皮麻类':'#C0392B','桑檀皮类':'#2E86C1','瑞香皮类':'#27AE60','藤皮类':'#8E44AD',
                 '竹类':'#D68910','草类':'#16A085','叶麻类和籽毛类':'#E67E22','木浆':'#566573'}
marker_map = {'韧皮麻类':'o','桑檀皮类':'s','瑞香皮类':'D','藤皮类':'^',
              '竹类':'v','草类':'P','叶麻类和籽毛类':'*','木浆':'X'}
# Chinese-to-English display mappings.
cat_en = {'韧皮麻类':'Bast (hemp/ramie)','桑檀皮类':'Mulberry/Pteroceltis bark','瑞香皮类':'Daphne bark',
          '藤皮类':'Vine bark','竹类':'Bamboo','草类':'Grass','叶麻类和籽毛类':'Leaf-fiber & seed-hair','木浆':'Wood pulp'}
name_en = {'苎麻':'Ramie','大麻':'Hemp','亚麻':'Flax','大麻槿（红麻）':'Kenaf','黄麻':'Jute','木芙蓉':'Cotton rose',
           '构':'Broussonetia','楮':'Paper mulberry','桑':'Mulberry','青檀':'Pteroceltis',
           '结香（三桠）':'Edgeworthia','滇结香':'Yunnan Edgeworthia','土沉香':'Aquilaria','澜沧荛花':'Wikstroemia delavayi',
           '披针叶荛花（菲律宾荛花）':'Wikstroemia lanceolata','雁皮（日本雁皮）':'Gampi','白瑞香（辣构）':'Daphne papyracea','长瓣瑞香':'Daphne longilobata','狼毒':'Stellera',
           '紫藤':'Wisteria','葛藤':'Pueraria','毛竹':'Moso bamboo','苦竹':'Pleioblastus','慈竹':'Bambusa emeiensis',
           '稻草':'Rice straw','麦草':'Wheat straw','龙须草（拟金茅）':'Eulaliopsis','芦苇':'Reed',
           '蕉麻（马尼拉麻）':'Abaca','凤梨':'Pineapple','棉':'Cotton','杨木':'Poplar','桉木':'Eucalyptus'}

LATIN = {'苎麻':'Boehmeria nivea','大麻':'Cannabis sativa','亚麻':'Linum usitatissimum','大麻槿（红麻）':'Hibiscus cannabinus','黄麻':'Corchorus capsularis','木芙蓉':'Hibiscus mutabilis','构':'Broussonetia papyrifera','楮':'Broussonetia kazinoki','桑':'Morus alba','青檀':'Pteroceltis tatarinowii','结香（三桠）':'Edgeworthia chrysantha','滇结香':'Edgeworthia gardneri','土沉香':'Aquilaria sinensis','澜沧荛花':'Wikstroemia delavayi','披针叶荛花（菲律宾荛花）':'Wikstroemia lanceolata','雁皮（日本雁皮）':'Wikstroemia sikokiana','白瑞香（辣构）':'Daphne papyracea','长瓣瑞香':'Daphne longilobata','狼毒':'Stellera chamaejasme','紫藤':'Wisteria sinensis','葛藤':'Pueraria montana','毛竹':'Phyllostachys edulis','苦竹':'Pleioblastus amarus','慈竹':'Bambusa emeiensis','稻草':'Oryza sativa','麦草':'Triticum aestivum','龙须草（拟金茅）':'Eulaliopsis binata','芦苇':'Phragmites australis','蕉麻（马尼拉麻）':'Musa textilis','凤梨':'Ananas comosus','棉':'Gossypium sp.','杨木':'Populus sp.','桉木':'Eucalyptus sp.'}



def apply_override(offs, names, override):
    "Replace automatic label offsets using a reference-name-to-offset mapping."
    out=list(offs)
    for i,nm in enumerate(names):
        key=nm.split('（')[0].split('(')[0]
        if key in override:
            dx,dy=override[key]; out[i]=(dx,dy,'left' if dx>=0 else 'right')
    return out

def auto_offsets(coords, dist=11):
    import numpy as _np, math as _m
    pts=_np.asarray(coords); n=len(pts); out=[]
    for i in range(n):
        dd=_np.hypot(pts[:,0]-pts[i,0],pts[:,1]-pts[i,1]); dd[i]=1e9
        j=int(dd.argmin()); ddx=pts[i,0]-pts[j,0]; ddy=pts[i,1]-pts[j,1]
        if abs(ddx)<1e-9 and abs(ddy)<1e-9: ang=90 if i%2==0 else -90
        else: ang=_m.degrees(_m.atan2(ddy,ddx))
        rad=_m.radians(ang); dx=dist*_m.cos(rad); dy=dist*_m.sin(rad)
        out.append((dx,dy,'left' if dx>=0 else 'right'))
    return out

def draw_ellipse(x,y,ax,color):
    if len(x)<3: return
    cov=np.cov(x,y); ev,evec=np.linalg.eigh(cov); o=ev.argsort()[::-1]; ev,evec=ev[o],evec[:,o]
    ang=np.degrees(np.arctan2(evec[1,0],evec[0,0]))
    w=2*np.sqrt(max(ev[0],0)*5.991); h=2*np.sqrt(max(ev[1],0)*5.991)
    ax.add_patch(Ellipse((x.mean(),y.mean()),w,h,angle=ang,facecolor=color,alpha=0.08,edgecolor=color,linewidth=1.3,linestyle='--'))

def make_plot(lang):
    cjk=_font(11); cjk_sm=_font(9.5); cjk_xs=_font(7)
    fig,ax=plt.subplots(figsize=((14,9.5) if lang=='en' else (12,9.5)),dpi=200)
    fig.patch.set_facecolor('white'); ax.set_facecolor('white')
    for cat in unique_cats:
        m=categories==cat; xc,yc,nc=coords[m,0],coords[m,1],names[m]
        color=color_palette.get(cat,'#333'); marker=marker_map.get(cat,'o')
        lbl = cat if lang=='zh' else cat_en.get(cat,cat)
        ax.scatter(xc,yc,c=color,marker=marker,s=65,edgecolors='white',linewidths=0.4,label=lbl,zorder=3,alpha=0.9)
        draw_ellipse(xc,yc,ax,color)
    # Chinese plots show names; English plots use numbers and a scientific-name key.
    if lang=='zh':
        _offs=auto_offsets(coords,dist=15)
        _ov_zh={'长瓣瑞香':(0,-12),'澜沧荛花':(0,12),'土沉香':(11,-7),'白瑞香':(11,7),
                '结香':(-11,7),'滇结香':(11,-2),'雁皮':(-12,-7),'狼毒':(-12,7),
                '毛竹':(0,12),'苦竹':(12,6),'慈竹':(-12,-7),'麦草':(-13,1),'龙须草':(12,-7),
                '芦苇':(-12,6),'凤梨':(0,12),'稻草':(-1,11),'桉木':(-12,6),'杨木':(-12,-7)}
        _offs=apply_override(_offs,names,_ov_zh)
        for i in range(len(names)):
            dx,dy,ha=_offs[i]
            ax.annotate(names[i].split('（')[0].split('(')[0],(coords[i,0],coords[i,1]),
                        xytext=(dx,dy),textcoords='offset points',
                        fontproperties=_font(8.5),color=color_palette.get(categories[i],'#333'),
                        ha=ha,va='center',zorder=6)
    else:
        order=list(dict.fromkeys(categories))
        idx_sorted=[i for ct in order for i in range(len(names)) if categories[i]==ct]
        num={i:k+1 for k,i in enumerate(idx_sorted)}
        _offs=auto_offsets(coords,dist=11)
        _ov_en={'毛竹':(0,16),'苦竹':(15,9),'慈竹':(-15,-9),'麦草':(-16,2),'龙须草':(15,-9),
                '芦苇':(-15,9),'凤梨':(0,16),'稻草':(-2,14),'桉木':(-15,8),'杨木':(-15,-9)}
        _offs=apply_override(_offs,names,_ov_en)
        for i in range(len(names)):
            dx,dy,ha=_offs[i]
            ax.annotate(str(num[i]),(coords[i,0],coords[i,1]),xytext=(dx,dy),textcoords='offset points',
                        fontsize=9,fontweight='bold',color=color_palette.get(categories[i],'#333'),ha=ha,va='center',zorder=6)
        _lines='\n'.join(f"{num[i]}. {LATIN.get(names[i],names[i])}" for i in idx_sorted)
        ax.text(1.02,0.99,_lines,transform=ax.transAxes,va='top',ha='left',fontsize=8,fontstyle='italic',
                bbox=dict(boxstyle='round,pad=0.5',facecolor='#fafafa',edgecolor='#ccc'))
    ax.set_xlabel(f'PC1 ({var[0]:.1f}%)',fontsize=13,fontweight='bold',labelpad=6)
    ax.set_ylabel(f'PC2 ({var[1]:.1f}%)',fontsize=13,fontweight='bold',labelpad=6)
    ax.tick_params(labelsize=11,width=0.8)
    ax.axhline(0,color='#d0d0d0',lw=0.5,zorder=0); ax.axvline(0,color='#d0d0d0',lw=0.5,zorder=0)
    for sp in ['top','right']: ax.spines[sp].set_visible(False)
    for sp in ['bottom','left']: ax.spines[sp].set_linewidth(1.0); ax.spines[sp].set_color('#444')
    title_txt = '纤维类别' if lang=='zh' else 'Fiber category'
    leg=ax.legend(loc='upper left',frameon=True,edgecolor='#333',facecolor='white',framealpha=0.95,prop=cjk_sm)
    leg.set_title(title_txt, prop=cjk); leg.get_frame().set_linewidth(1.2)
    cum_txt = f'前两维累计方差: {var[0]+var[1]:.1f}%' if lang=='zh' else f'Cumulative variance: {var[0]+var[1]:.1f}%'
    ax.text(0.98,0.02,cum_txt,transform=ax.transAxes,ha='right',va='bottom',fontproperties=cjk_sm,fontstyle='italic',color='#666',
            bbox=dict(boxstyle='round,pad=0.3',facecolor='#f8f8f8',edgecolor='#ccc',linewidth=0.8))
    plt.tight_layout()
    base = 'Fig_PCA_ZH' if lang=='zh' else 'Fig_PCA_EN'
    for ext in ('png','tiff'):
        out=os.path.join(OUTPUT_DIR, base+'.'+ext)
        fig.savefig(out,dpi=300,bbox_inches='tight',facecolor='white')
        print('Saved:',out)
    plt.close(fig)

PLOT_LANGUAGES = ['zh', 'en'] if os.environ.get('FIBERQUANT_PLOT_LANGUAGE', 'en') == 'both' else [os.environ.get('FIBERQUANT_PLOT_LANGUAGE', 'en')]
if any(value not in ('en', 'zh') for value in PLOT_LANGUAGES):
    raise ValueError('FIBERQUANT_PLOT_LANGUAGE must be en, zh or both.')

for lang in PLOT_LANGUAGES:
    make_plot(lang)
