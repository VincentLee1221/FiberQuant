"FiberQuant\nHandmade-paper fiber identification with history, PDF reporting, and English/Chinese localization."
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os, sys, re, json, datetime, io, tempfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from matplotlib.patches import Ellipse

try:
    from PIL import Image, ImageTk, ImageDraw, ImageFilter
    PIL_ENABLED = True
except ImportError:
    PIL_ENABLED = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm, mm
    from reportlab.lib import colors as rl_colors
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    REPORTLAB_ENABLED = True
except ImportError:
    REPORTLAB_ENABLED = False

# Global configuration
def get_resource_path(p):
    return os.path.join(sys._MEIPASS if hasattr(sys, '_MEIPASS') else os.path.dirname(os.path.abspath(__file__)), p)

# Store user history and reports outside the packaged resources.
def get_user_data_dir():
    if hasattr(sys, '_MEIPASS'):
        # Use the user's home directory for the packaged application.
        d = os.path.join(os.path.expanduser("~"), "FiberQuant_Data")
        # Migrate a legacy data directory only when the current directory does not exist.
        if not os.path.exists(d):
            for legacy_name in ("PaperFiber_Data", "FiberID_Data"):
                old_d = os.path.join(os.path.expanduser("~"), legacy_name)
                if os.path.isdir(old_d):
                    try:
                        os.rename(old_d, d)
                    except OSError:
                        pass  # If migration fails, create the normal empty directory without blocking startup.
                    break
    else:
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_data")
    os.makedirs(d, exist_ok=True)
    return d

IMAGE_FOLDER = get_resource_path("images")
if not os.path.isdir(IMAGE_FOLDER):
    IMAGE_FOLDER = get_resource_path("纤维图片")  # Legacy resource directory.
USER_DATA_DIR = get_user_data_dir()
HISTORY_FILE = os.path.join(USER_DATA_DIR, "history.json")
SUPPORT_FMT = (".jpg", ".jpeg", ".png", ".bmp")
MAX_IMG_W, MAX_IMG_H = 600, 400
# Embedded chart scale; 1.0 preserves the normal application layout.
# The environment variables also support automated figure capture.
try:
    GUI_FIG_SCALE = float(os.environ.get("FIBERQUANT_GUI_FIG_SCALE", "1.0"))
except ValueError:
    GUI_FIG_SCALE = 1.0
GUI_FIG_SCALE = min(1.0, max(0.50, GUI_FIG_SCALE))
HIDE_GUI_PLOT_TOOLBAR = os.environ.get("FIBERQUANT_HIDE_PLOT_TOOLBAR", "0") == "1"

def gui_figsize(base_w, base_h):
    "Return embedded GUI chart dimensions, optionally controlled by environment variables."
    try:
        width = float(os.environ.get("FIBERQUANT_GUI_FIG_WIDTH_IN", base_w * GUI_FIG_SCALE))
        height = float(os.environ.get("FIBERQUANT_GUI_FIG_HEIGHT_IN", base_h * GUI_FIG_SCALE))
    except ValueError:
        width, height = base_w * GUI_FIG_SCALE, base_h * GUI_FIG_SCALE
    return max(6.0, width), max(4.5, height)

if not hasattr(sys, '_MEIPASS') and not os.path.exists(IMAGE_FOLDER):
    os.makedirs(IMAGE_FOLDER)

plt.rcParams['axes.unicode_minus'] = False
for _fn in ['Microsoft YaHei', 'SimHei', 'SimSun', 'KaiTi']:
    try:
        plt.rcParams['font.sans-serif'] = [_fn] + plt.rcParams['font.sans-serif']
        break
    except Exception:
        pass

# English and optional Chinese localization
# English fiber display names
FIBER_NAME_EN = {
    "苎麻": "Ramie", "大麻": "Hemp", "亚麻": "Flax",
    "大麻槿（红麻）": "Kenaf", "黄麻": "Jute", "木芙蓉": "Cotton Rose",
    "构": "Paper Mulberry (Gou)", "楮": "Paper Mulberry (Chu)", "桑": "Mulberry", "青檀": "Pteroceltis",
    "结香（三桠）": "Edgeworthia chrysantha", "滇结香": "Yunnan Edgeworthia",
    "土沉香": "Aquilaria sinensis", "澜沧荛花": "Wikstroemia delavayi",
    "披针叶荛花（菲律宾荛花）": "Wikstroemia lanceolata", "雁皮（日本雁皮）": "Diplomorpha sikokiana",
    "白瑞香（辣构）": "Daphne papyracea", "长瓣瑞香": "Daphne longilobata", "狼毒": "Stellera chamaejasme",
    "紫藤": "Wisteria", "葛藤": "Kudzu",
    "毛竹": "Moso Bamboo", "苦竹": "Pleioblastus amarus", "慈竹": "Bambusa emeiensis",
    "稻草": "Rice Straw", "麦草": "Wheat Straw",
    "龙须草（拟金茅）": "Eulaliopsis binata", "芦苇": "Reed",
    "蕉麻（马尼拉麻）": "Manila Hemp (Abaca)", "凤梨": "Pineapple Leaf", "棉": "Cotton",
    "杨木": "Poplar", "桉木": "Eucalyptus",
}

# Scientific names for the 33 references; italicized in English plots.
FIBER_LATIN = {
    "苎麻":"Boehmeria nivea","大麻":"Cannabis sativa","亚麻":"Linum usitatissimum",
    "大麻槿（红麻）":"Hibiscus cannabinus","黄麻":"Corchorus capsularis","木芙蓉":"Hibiscus mutabilis",
    "构":"Broussonetia papyrifera","楮":"Broussonetia kazinoki","桑":"Morus alba","青檀":"Pteroceltis tatarinowii",
    "结香（三桠）":"Edgeworthia chrysantha","滇结香":"Edgeworthia gardneri","土沉香":"Aquilaria sinensis",
    "澜沧荛花":"Wikstroemia delavayi","披针叶荛花（菲律宾荛花）":"Wikstroemia lanceolata","雁皮（日本雁皮）":"Wikstroemia sikokiana",
    "白瑞香（辣构）":"Daphne papyracea","长瓣瑞香":"Daphne longilobata","狼毒":"Stellera chamaejasme",
    "紫藤":"Wisteria sinensis","葛藤":"Pueraria montana",
    "毛竹":"Phyllostachys edulis","苦竹":"Pleioblastus amarus","慈竹":"Bambusa emeiensis",
    "稻草":"Oryza sativa","麦草":"Triticum aestivum","龙须草（拟金茅）":"Eulaliopsis binata","芦苇":"Phragmites australis",
    "蕉麻（马尼拉麻）":"Musa textilis","凤梨":"Ananas comosus","棉":"Gossypium sp.",
    "杨木":"Populus sp.","桉木":"Eucalyptus sp.",
}

# English display translations of 11 descriptive fields for 33 references.
FIBER_DESC_EN = {
    "苎麻":{"颜色":"Brick-red, dark wine-red, magenta, or bluish purple","纤维形态":"Long and wide, large width variation, wider in middle, narrow at both ends","表面纹理":"Distinct cross-nodes, mostly dense fine cross-markings","细胞腔":"Indistinct, slightly wide","端部形态":"Cut-off or broom-like spread ends","胶质膜":"Not mentioned","纹孔形态":"Not mentioned","分丝帚化":"Distinct","球状膨大":"Not mentioned","杂细胞":"Not mentioned","非细胞杂质":"Not mentioned"},
    "大麻":{"颜色":"Red-brown, dark wine-red, or magenta","纤维形态":"Long, large width variation","表面纹理":"Distinct cross-nodes, some slightly thickened","细胞腔":"Indistinct, barely visible","端部形态":"Pointed or blunt ends, or cut-off","胶质膜":"Not mentioned","纹孔形态":"Not mentioned","分丝帚化":"Mostly broom-shaped","球状膨大":"Not mentioned","杂细胞":"Not mentioned","非细胞杂质":"Not mentioned"},
    "亚麻":{"颜色":"Rose-red, brick-red, or magenta","纤维形态":"Thicker in middle, even width","表面纹理":"Distinct cross-nodes, bamboo-joint shaped","细胞腔":"Visible in middle, very narrow at ends","端部形态":"Cut-off or pointed ends","胶质膜":"Not mentioned","纹孔形态":"Not mentioned","分丝帚化":"Present","球状膨大":"Not mentioned","杂细胞":"Rarely observed","非细胞杂质":"Not mentioned"},
    "大麻槿（红麻）":{"颜色":"Tan-yellow, brick-red, red-purple, or blue-violet","纤维形态":"Even width, slightly curved","表面纹理":"Distinct cross-nodes, some thickened and raised","细胞腔":"Very distinct","端部形态":"Pointed at both ends, or slightly blunt","胶质膜":"Not mentioned","纹孔形态":"Not mentioned","分丝帚化":"Difficult to observe","球状膨大":"Not mentioned","杂细胞":"None","非细胞杂质":"None"},
    "黄麻":{"颜色":"Tan-yellow, sepia, or brown-blue","纤维形态":"Similar width/length, uneven within single fiber","表面纹理":"Distinct cross-nodes, fairly dense","细胞腔":"Very distinct, uneven width","端部形态":"Pointed at both ends","胶质膜":"Not mentioned","纹孔形态":"Not mentioned","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Occasional parenchyma fragments","非细胞杂质":"Occasional waxy material"},
    "木芙蓉":{"颜色":"Yellow-brown or brick-red","纤维形态":"Uneven width overall","表面纹理":"Cross-nodes present, some fine and dense","细胞腔":"Distinct lumen","端部形态":"Pointed at both ends","胶质膜":"Sparse, very thin","纹孔形态":"Not mentioned","分丝帚化":"Slight fibrillation","球状膨大":"Not mentioned","杂细胞":"Rarely seen","非细胞杂质":"Not mentioned"},
    "构":{"颜色":"Brick-red, wine-red, or magenta","纤维形态":"Curved and long, slight width variation","表面纹理":"Distinct cross-nodes","细胞腔":"Generally unclear, faintly visible in some","端部形态":"Pointed, some branched or antler-shaped","胶质膜":"Visible above 200x magnification","纹孔形态":"Sieve tubes with ladder-shaped pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Latex tubes, sieve tubes","非细胞杂质":"Abundant calcium oxalate crystals"},
    "楮":{"颜色":"Brick-red, wine-red, or magenta","纤维形态":"Smooth and even, uniform width","表面纹理":"Shallow cross-nodes overall","细胞腔":"Variable width, not very distinct","端部形态":"Pointed or branched","胶质膜":"Wrinkled accumulation at fiber ends","纹孔形态":"Not mentioned","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Latex tubes, sieve tubes","非细胞杂质":"Calcium oxalate crystals present"},
    "桑":{"颜色":"Brick-red, wine-red, or magenta","纤维形态":"Fairly straight, smooth surface, uniform width","表面纹理":"Shallow sparse cross-nodes","细胞腔":"Not mentioned","端部形态":"Pointed or branched ends","胶质膜":"Sleeve-shaped","纹孔形态":"Sieve tubes with ladder pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Latex tubes, sieve tubes","非细胞杂质":"Calcium oxalate crystals"},
    "青檀":{"颜色":"Wine-red, red-purple, or blue-violet","纤维形态":"Slender, uniform width","表面纹理":"Shallow oblique cross-nodes","细胞腔":"Partly visible, distinct lumen","端部形态":"Tapered or branched","胶质膜":"Present but hard to find","纹孔形态":"Sieve tubes with ladder pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Sieve tubes, parenchyma","非细胞杂质":"Calcium oxalate crystals present"},
    "结香（三桠）":{"颜色":"Yellow-brown or brownish blue-violet","纤维形态":"Soft, straight, slender; middle section widened","表面纹理":"Clear and dense cross-nodes","细胞腔":"Wide and distinct in widened section","端部形态":"Tapers then swells at tip, mallet-shaped","胶质膜":"Occasionally very thin","纹孔形态":"Sieve tubes with longitudinal pits","分丝帚化":"Not mentioned","球状膨大":"Present, sometimes bead-like","杂细胞":"Sieve tubes, parenchyma","非细胞杂质":"Calcium oxalate crystals present"},
    "滇结香":{"颜色":"Yellow-brown or brownish blue-violet","纤维形态":"Soft and slender, middle distinctly bulging","表面纹理":"Clear and dense cross-nodes","细胞腔":"Wide and distinct in widened section","端部形态":"Mallet-shaped ends","胶质膜":"Occasionally very thin","纹孔形态":"Sieve tubes with longitudinal pits","分丝帚化":"Not mentioned","球状膨大":"Present in some fibers","杂细胞":"Sieve tubes, parenchyma","非细胞杂质":"Calcium oxalate crystals present"},
    "土沉香":{"颜色":"Yellow-brown or brown-blue","纤维形态":"Middle section distinctly widened","表面纹理":"Very clear and dense cross-nodes","细胞腔":"Distinct in thick fibers","端部形态":"Pointed, blunt, or branched","胶质膜":"Not mentioned","纹孔形态":"Sieve tubes with longitudinal pits","分丝帚化":"Not mentioned","球状膨大":"Appears after prolonged soaking","杂细胞":"Sieve tubes, parenchyma","非细胞杂质":"No calcium oxalate crystals found"},
    "澜沧荛花":{"颜色":"Yellow-brown to blue-violet","纤维形态":"Fine and soft, middle somewhat widened","表面纹理":"Very fine and dense cross-nodes","细胞腔":"Distinctly widened in middle","端部形态":"Pointed, blunt, or branched","胶质膜":"Not mentioned","纹孔形态":"Not mentioned","分丝帚化":"Not mentioned","球状膨大":"Relatively common","杂细胞":"Sieve tubes, parenchyma","非细胞杂质":"No calcium oxalate crystals found"},
    "披针叶荛花（菲律宾荛花）":{"颜色":"Yellow-brown, brown-blue to blue-violet","纤维形态":"Fine and long, middle widened","表面纹理":"Distinct cross-nodes","细胞腔":"Visible in widened section","端部形态":"Rod-shaped with dark dot at tip, fish-head-like","胶质膜":"Not mentioned","纹孔形态":"Sieve tubes with aligned pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Sieve tubes, parenchyma","非细胞杂质":"Calcium oxalate crystals visible"},
    "雁皮（日本雁皮）":{"颜色":"Yellow-brown, brown-blue to blue-violet","纤维形态":"Soft, often curved and twisted","表面纹理":"Distinct cross-nodes, fine and dense","细胞腔":"Distinct throughout entire length","端部形态":"Pointed, blunt, or branched","胶质膜":"Not mentioned","纹孔形态":"Sieve tubes with aligned pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Sieve tubes, parenchyma","非细胞杂质":"No calcium oxalate crystals found"},
    "白瑞香（辣构）":{"颜色":"Yellow-brown to blue-violet","纤维形态":"Soft and long, middle section widened","表面纹理":"Very distinct and dense cross-nodes","细胞腔":"Middle section distinctly widened","端部形态":"Blunt, pointed, or branched","胶质膜":"Not mentioned","纹孔形态":"Sieve tubes with longitudinal pits","分丝帚化":"Not mentioned","球状膨大":"Appears with excessive swelling","杂细胞":"Sieve tubes, parenchyma","非细胞杂质":"No calcium oxalate crystals found"},
    "长瓣瑞香":{"颜色":"Yellow-brown to blue-violet","纤维形态":"Fine and even, middle slightly widened","表面纹理":"Clear fine dense cross-nodes","细胞腔":"Widened section fairly clear","端部形态":"Pointed, rod-shaped, or branched","胶质膜":"Not mentioned","纹孔形态":"Sieve tubes with aligned pits","分丝帚化":"Not mentioned","球状膨大":"Appears with full swelling","杂细胞":"Sieve tubes, parenchyma","非细胞杂质":"No calcium oxalate crystals found"},
    "狼毒":{"颜色":"Brown-blue to blue-violet","纤维形态":"Fine and long, middle distinctly widened","表面纹理":"Clear and dense cross-nodes","细胞腔":"Distinctly widened in middle","端部形态":"Pointed, blunt, or branched","胶质膜":"Not mentioned","纹孔形态":"Sieve tubes with longitudinal pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Parenchyma, sieve tubes","非细胞杂质":"Not mentioned"},
    "紫藤":{"颜色":"Brown to blue-violet","纤维形态":"Short and fine, smooth and soft","表面纹理":"Fine and dense under high magnification","细胞腔":"Variable size","端部形态":"Tapered, slightly rounded at tip","胶质膜":"Sparse, extremely thin","纹孔形态":"Not mentioned","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Occasional stone cells","非细胞杂质":"Not mentioned"},
    "葛藤":{"颜色":"Red to blue-violet","纤维形态":"Very fine and soft","表面纹理":"Distinct fine cross-nodes","细胞腔":"Not very distinct","端部形态":"Tapered or blunt-pointed","胶质膜":"Distinct pectin membrane visible","纹孔形态":"Sieve tubes with oblique pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Mainly sieve tubes","非细胞杂质":"Abundant calcium oxalate crystals"},
    "毛竹":{"颜色":"Yellow-brown to blue-violet","纤维形态":"Tough fibers straight, tracheids wide and soft","表面纹理":"Fine small cross-nodes visible","细胞腔":"Tough fibers narrow, tracheids wide","端部形态":"Tough fibers pointed, tracheids blunt/flat","胶质膜":"Not mentioned","纹孔形态":"Vessels covered with rectangular pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Parenchyma, stone cells, vessels","非细胞杂质":"Not mentioned"},
    "苦竹":{"颜色":"Yellow-brown to blue-violet","纤维形态":"Tough fibers straight, tracheids wide and soft","表面纹理":"Cross-nodes present","细胞腔":"Tough fibers narrow, tracheids wide","端部形态":"Tough fibers pointed, tracheids round-headed","胶质膜":"Not mentioned","纹孔形态":"Vessels covered with slit-like pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Parenchyma, stone cells, vessels","非细胞杂质":"Not mentioned"},
    "慈竹":{"颜色":"Dark brown to blue-violet","纤维形态":"Tough fibers straight, tracheids spirally twisted","表面纹理":"Cross-nodes present","细胞腔":"Tough fibers narrow, tracheids wide","端部形态":"Tough fibers pointed, tracheids blunt or round","胶质膜":"Not mentioned","纹孔形态":"Vessel pits fine elliptical","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Parenchyma, vessels","非细胞杂质":"Not mentioned"},
    "稻草":{"颜色":"Bluish-brown to blue-violet","纤维形态":"Short and fine","表面纹理":"Fine cross-nodes present","细胞腔":"Indistinct","端部形态":"Tapered at both ends","胶质膜":"Not mentioned","纹孔形态":"Vessel reticulate pits, fine and small","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Abundant parenchyma, vessels, epidermal cells","非细胞杂质":"Not mentioned"},
    "麦草":{"颜色":"Generally blue-violet","纤维形态":"Tough fibers straight","表面纹理":"Distinct cross-nodes present","细胞腔":"Tough fibers narrow, tracheids wide","端部形态":"Tough fibers pointed, tracheids blunt","胶质膜":"Not mentioned","纹孔形态":"Vessel pits fine and dense","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Abundant parenchyma, vessels","非细胞杂质":"Not mentioned"},
    "龙须草（拟金茅）":{"颜色":"Brick-red to blue-violet","纤维形态":"Fine and long","表面纹理":"Fairly clear cross-nodes","细胞腔":"Narrow, often invisible","端部形态":"Pointed ends","胶质膜":"Not mentioned","纹孔形态":"Vessels with rectangular pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Parenchyma, vessels, epidermal cells","非细胞杂质":"Not mentioned"},
    "芦苇":{"颜色":"Bluish-brown to blue-violet","纤维形态":"Short and fine","表面纹理":"Fine cross-nodes present","细胞腔":"Narrow","端部形态":"Tapered at both ends","胶质膜":"Not mentioned","纹孔形态":"Parenchyma with fine pores","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Parenchyma, vessels, epidermal cells","非细胞杂质":"Not mentioned"},
    "蕉麻（马尼拉麻）":{"颜色":"Brick-red to magenta","纤维形态":"Clear morphology, soft ribbon-shaped","表面纹理":"Some with fine dense cross-nodes","细胞腔":"Some with wide lumen","端部形态":"Tapered","胶质膜":"Not mentioned","纹孔形态":"Parenchyma with fine pores","分丝帚化":"Present at high beating degree","球状膨大":"Not mentioned","杂细胞":"Parenchyma cells","非细胞杂质":"Not mentioned"},
    "凤梨":{"颜色":"Wine-red to magenta","纤维形态":"Very fine and long, smooth surface","表面纹理":"Shallow sparse cross-nodes under high magnification","细胞腔":"Slightly wide, continuous","端部形态":"Tapered, mostly blunt-pointed","胶质膜":"Transparent pectin membrane at ends","纹孔形态":"Vessel pits as transverse slits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Few parenchyma and vessels","非细胞杂质":"Not mentioned"},
    "棉":{"颜色":"Standard wine-red","纤维形态":"Irregular spiral, natural twist","表面纹理":"No distinct texture","细胞腔":"Fairly distinct, variable width","端部形态":"One end attached to seed coat","胶质膜":"Not mentioned","纹孔形态":"Not mentioned","分丝帚化":"Present after heavy beating","球状膨大":"Not mentioned","杂细胞":"None","非细胞杂质":"None"},
    "杨木":{"颜色":"Generally blue","纤维形态":"Willow-leaf or spindle shaped","表面纹理":"Shallow cross-nodes, not distinct","细胞腔":"Wide","端部形态":"Tapered at both ends","胶质膜":"Not mentioned","纹孔形态":"Vessels covered with bordered pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Vessels and wood rays","非细胞杂质":"Not mentioned"},
    "桉木":{"颜色":"Mainly blue-violet","纤维形态":"Libriform fibers fairly fine","表面纹理":"Fine cross-nodes present","细胞腔":"Libriform fiber lumen clear","端部形态":"Libriform fibers pointed, tracheids blunt","胶质膜":"Not mentioned","纹孔形态":"Vessels covered with pits","分丝帚化":"Not mentioned","球状膨大":"Not mentioned","杂细胞":"Wood rays and vessels","非细胞杂质":"Not mentioned"},
}

# English labels for the reference-information view.
DETAIL_FIELD_LABELS_EN = {
    "颜色":"Color", "纤维形态":"Morphology", "表面纹理":"Surface",
    "细胞腔":"Lumen", "端部形态":"End shape",
    "胶质膜":"Pectin membrane", "纹孔形态":"Pit morphology", "分丝帚化":"Fibrillation",
    "球状膨大":"Bulbous swelling", "杂细胞":"Associated cells", "非细胞杂质":"Non-cell inclusions",
    "平均值":"Mean", "最大值":"Max", "最小值":"Min", "长宽比":"L/W ratio",
}

_NM = "Not mentioned"  # Abbreviations

# English class labels
CATEGORY_EN = {
    "韧皮麻类": "Bast (hemp/ramie)",
    "桑檀皮类": "Mulberry/Pteroceltis",
    "瑞香皮类": "Daphne bark",
    "藤皮类": "Vine bark",
    "竹类": "Bamboo",
    "草类": "Grass",
    "叶麻类和籽毛类": "Leaf-fiber & seed-hair",
    "木浆": "Wood pulp",
    "全部类别": "All Categories",
}

# English color labels
COLOR_NAME_EN = {
    "棕黄色":"Tan Yellow","棕褐色":"Sepia","棕色":"Brown","深棕色":"Dark Brown",
    "棕红色":"Brick Red","玫瑰红色":"Rose Red","红色":"Red","酒红色":"Wine Red","深酒红色":"Dark Wine",
    "紫红色":"Magenta","红紫色":"Red-Purple",
    "棕蓝色":"Brown-Blue","蓝偏棕色":"Bluish Brown","棕偏蓝紫色":"Brown Violet","蓝紫色":"Blue-Violet","蓝色":"Blue",
    "黄棕色系":"Yellow-Brown Group","红棕/红色系":"Red Group","紫红色系":"Purple-Red Group","蓝紫/蓝色系":"Blue-Violet Group",
}

# Localized interface text
UI_TEXTS = {
    "zh": {
        "title": "FiberQuant",
        "banner_title": "FiberQuant  纸张纤维鉴定系统",
        "subtitle": "收录33种纤维  │  MCA智能鉴定",
        "tab_query": "  📋 纤维信息查询  ",
        "tab_identify": "  🔬 未知纤维鉴定  ",
        "tab_history": "  📚 历史记录  ",
        "lang_toggle": "EN",
        "category": "类别：",
        "search": "搜索：",
        "fiber_list": "纤维列表",
        "detail_info": "详细信息",
        "size_props": "尺寸特性",
        "fiber_length": "【纤维长度】",
        "fiber_width": "【纤维宽度】",
        "appearance": "外观与结构特征",
        "other_feat": "其他特征",
        "micro_image": "纤维显微图片",
        "no_image": "暂无「{}」图片\n请放入「纤维图片」文件夹",
        "input_features": " 录入未知纤维特征",
        "fiber_name": "纤维名称",
        "color_select": "●  纤维颜色（多选）",
        "morph_section": "纤维形态与表面",
        "end_section": "端部形态（可多选）",
        "other_section": "其他形态特征",
        "associate_section": "伴生物特征",
        "uneven": "粗细不均匀度",
        "node": "横节纹明显度",
        "lumen": "细胞腔明显度",
        "end_type": "端部类型",
        "end_sharp": "尖锐",
        "end_blunt": "钝圆",
        "end_branch": "分枝",
        "pit": "纹孔明显度",
        "fibril": "分丝帚化程度",
        "pectin": "胶质膜明显度",
        "ball": "球状膨大",
        "crystal": "草酸钙晶体",
        "vessel": "导管",
        "sieve": "筛管",
        "ord_0": "无/不明显", "ord_1": "中等", "ord_2": "明显",
        "bin_0": "无", "bin_1": "有",
        "btn_run": "🔬 开始鉴定",
        "btn_export_excel": "📥 导出Excel",
        "btn_export_pdf": "📄 导出PDF报告",
        "btn_clear": "🗑 清空",
        "btn_save_history": "💾 保存到历史",
        "color_map_prefix": "  → 红紫系={}  黄棕系={}  蓝紫系={}",
        "result_placeholder": ("\n  请在左侧选择特征，然后点击「开始鉴定」\n\n"
                               "  系统将自动完成：\n"
                               "  1. 颜色多选 → 三色系二值化\n"
                               "  2. 特征选择 → 16维定量向量\n"
                               "  3. MCA 投影（Benzécri 修正）\n"
                               "  4. 距离排序 + 图片展示"),
        "res_feat_vec": "① 定量特征向量",
        "res_mca": "② MCA Dim1×Dim2（Benzécri 修正）",
        "res_dist": "③ MCA 距离排序",
        "res_top3": "④ 最相似的3种纤维",
        "res_conclusion": "⑤ 鉴定结论",
        "res_confidence": "⑥ 鉴定置信度",
        "rank": "排名", "fiber_name_col": "纤维名称", "category_col": "纤维类别", "distance_col": "MCA距离",
        "unknown": "未知",
        "no_fiber_image": "暂无图片",
        "img_load_fail": "(加载失败)",
        "ready": "  就绪  │  {} 种纤维  │  MCA 已拟合（Benzécri）",
        "warn_no_name": "请先填写纤维名称！",
        "tip": "提示",
        "ok": "成功",
        "exported_to": "已导出至：\n{}",
        "id_done": "  鉴定完成  │  「{}」→ 最相似：{}（{}）",
        "history_status": "  历史记录  │  共保存 {} 条记录",
        "history_title": " 历史鉴定记录",
        "history_empty": "暂无历史记录\n\n完成鉴定后点击「保存到历史」即可记录",
        "btn_view": "查看",
        "btn_delete": "删除",
        "btn_export_history": "📥 导出全部记录",
        "btn_clear_history": "🗑 清空历史",
        "history_time": "时间",
        "history_name": "样品名称",
        "history_top1": "最相似纤维",
        "history_cat": "判定类别",
        "history_dist": "距离",
        "history_action": "操作",
        "confirm_delete": "确认删除该记录？",
        "confirm_clear_all": "确认清空全部历史记录？此操作不可恢复！",
        "history_saved": "已保存到历史记录",
        "history_deleted": "记录已删除",
        "conclusion_text": "未知纤维「{}」在 MCA 空间中最接近「{}」（{}，距离 {:.4f}）。\n\n前三相似纤维：\n{}\n综合判断，该未知纤维最可能属于「{}」类别。",
        "conf_high": "高置信度", "conf_mid": "中等置信度", "conf_low": "低置信度",
        "conf_high_desc": "Top1 与 Top2 距离差距明显，鉴定结果可靠。",
        "conf_mid_desc": "Top1 与 Top2 距离接近，建议结合其他证据辅助判断。",
        "conf_low_desc": "前几名距离非常接近，鉴定不确定，强烈建议结合纤维尺寸、染色等其他证据综合判断。",
        "conf_metric": "区分度指标 = (d2 - d1) / d1 = {:.3f}",
        "pdf_warn_missing": "需要安装 reportlab 库：pip install reportlab",
        "report_title": "纤维鉴定报告",
        "report_sample": "样品名称",
        "report_date": "鉴定时间",
        "report_method": "鉴定方法",
        "report_method_val": "MCA（多重对应分析）+ Benzécri 修正",
        "report_section_input": "一、录入特征",
        "report_section_quant": "二、定量特征向量",
        "report_section_mca": "三、MCA 散点图",
        "report_section_dist": "四、距离排序（前10名）",
        "report_section_top3": "五、最相似的3种纤维",
        "report_section_conclusion": "六、鉴定结论",
        "report_section_conf": "七、鉴定置信度",
        "report_footer": "本报告由 FiberQuant 纸张纤维鉴定系统 V3.0 生成",
        "feature_input_label": "录入特征",
        # Level-2 assisted identification
        "lv2_panel_title": "🔬 二级精细鉴定（竹/草/木浆）",
        "lv2_expand": "▼ 展开",
        "lv2_collapse": "▲ 收起",
        "lv2_auto_notice": "⚠ 一级结果落在竹/草/木浆易混类群，建议补充以下杂细胞诊断特征以精细区分：",
        "lv2_manual_hint": "可补充观察以下杂细胞诊断特征，对竹/草/木浆易混类群进行精细分类：",
        "lv2_feat_stonecell": "石细胞",
        "lv2_feat_meshwall": "网壁细胞",
        "lv2_feat_woodray": "木射线",
        "lv2_feat_epiderm": "表皮细胞（带锯齿）",
        "lv2_btn_run": "🔬 运行二级鉴定",
        "lv2_btn_clear": "🗑 清空二级",
        "lv2_warn_no_level1": "请先完成一级鉴定。",
        "lv2_res_title": "二级精细鉴定结果",
        "lv2_res_mca": "二级 MCA Dim1×Dim2（竹/草/木浆 9 纤维）",
        "lv2_res_dist": "二级距离排序",
        "lv2_res_conclusion": "二级鉴定结论",
        "lv2_conclusion_text": "在二级 MCA 空间中，未知纤维「{}」最接近「{}」（{}，距离 {:.4f}）。\n该样本最可能属于「{}」类别。",
        "lv2_note_intra_class": "注：二级 MCA 基于 9 纤维 × 20 维特征（原 16 形态特征 + 4 杂细胞诊断）。Benzécri 修正后 Dim1×Dim2 累计惯量约 97%，在区分三大类的同时保留类内个体差异。",
        # Combined conclusion
        "final_conclusion_title": "⭐ 综合鉴定结论",
        "final_use_level2": "（以二级精细鉴定为准 — 一级结果属于易混类群）",
        "final_use_level1": "（以一级 MCA 鉴定为准）",
        "final_text": "未知纤维「{}」 →  最相似：「{}」  类别：「{}」",
        # Additional PDF report sections
        "report_section_level2": "八、二级精细鉴定（竹/草/木浆）",
        "report_section_final": "九、综合鉴定结论",
        "report_lv2_feat": "二级杂细胞诊断特征",
        "report_lv2_dist": "二级距离排序",
        "history_lv2_badge": "二级",
        "history_lv2_tip": "已运行二级精细鉴定（综合结论以二级为准）",
    },
    "en": {
        "title": "FiberQuant",
        "banner_title": "FiberQuant  —  Handmade Paper Fiber Identification",
        "subtitle": "33 Fibers  │  MCA-based Smart Identification",
        "tab_query": "  📋 Fiber Database  ",
        "tab_identify": "  🔬 Unknown Sample ID  ",
        "tab_history": "  📚 History  ",
        "lang_toggle": "中",
        "category": "Category:",
        "search": "Search:",
        "fiber_list": "Fiber List",
        "detail_info": "Details",
        "size_props": "Dimensional Properties",
        "fiber_length": "[Length]",
        "fiber_width": "[Width]",
        "appearance": "Morphology & Structure",
        "other_feat": "Other Features",
        "micro_image": "Microscopic Image",
        "no_image": "No image for \"{}\"\nPlace images in folder \"images\"",
        "input_features": " Enter Unknown Sample Features",
        "fiber_name": "Sample Name",
        "color_select": "●  Fiber Color (multi-select)",
        "morph_section": "Morphology & Surface",
        "end_section": "End Shape (multi-select)",
        "other_section": "Other Morphological Features",
        "associate_section": "Associated Features",
        "uneven": "Width Variation",
        "node": "Cross-node Visibility",
        "lumen": "Lumen Visibility",
        "end_type": "End Type",
        "end_sharp": "Pointed",
        "end_blunt": "Blunt",
        "end_branch": "Branched",
        "pit": "Pit Visibility",
        "fibril": "Fibrillation",
        "pectin": "Pectin Membrane",
        "ball": "Bulbous Swelling",
        "crystal": "Calcium Oxalate",
        "vessel": "Vessel",
        "sieve": "Sieve Tube",
        "ord_0": "None/Faint", "ord_1": "Moderate", "ord_2": "Distinct",
        "bin_0": "Absent", "bin_1": "Present",
        "btn_run": "🔬 Identify",
        "btn_export_excel": "📥 Export Excel",
        "btn_export_pdf": "📄 Export PDF",
        "btn_clear": "🗑 Clear",
        "btn_save_history": "💾 Save to History",
        "color_map_prefix": "  → Red-Purple={}  Yellow-Brown={}  Blue-Violet={}",
        "result_placeholder": ("\n  Select features on the left, then click \"Identify\"\n\n"
                               "  The system will automatically:\n"
                               "  1. Map colors → 3-color binary coding\n"
                               "  2. Build 16-dim quantitative vector\n"
                               "  3. Project onto MCA (Benzécri-corrected)\n"
                               "  4. Rank distances + show top images"),
        "res_feat_vec": "① Quantitative Feature Vector",
        "res_mca": "② MCA Dim1×Dim2 (Benzécri-corrected)",
        "res_dist": "③ MCA Distance Ranking",
        "res_top3": "④ Top-3 Most Similar Fibers",
        "res_conclusion": "⑤ Identification Conclusion",
        "res_confidence": "⑥ Confidence",
        "rank": "Rank", "fiber_name_col": "Fiber Name", "category_col": "Category", "distance_col": "MCA Dist.",
        "unknown": "Unknown",
        "no_fiber_image": "No Image",
        "img_load_fail": "(Load failed)",
        "ready": "  Ready  │  {} fibers loaded  │  MCA fitted (Benzécri)",
        "warn_no_name": "Please enter the sample name first!",
        "tip": "Notice",
        "ok": "Success",
        "exported_to": "Exported to:\n{}",
        "id_done": "  Done  │  \"{}\" → closest: {} ({})",
        "history_status": "  History  │  Saved records: {}",
        "history_title": " Identification History",
        "history_empty": "No history yet.\n\nClick \"Save to History\" after identification.",
        "btn_view": "View",
        "btn_delete": "Delete",
        "btn_export_history": "📥 Export All",
        "btn_clear_history": "🗑 Clear All",
        "history_time": "Time",
        "history_name": "Sample",
        "history_top1": "Closest Match",
        "history_cat": "Category",
        "history_dist": "Distance",
        "history_action": "Action",
        "confirm_delete": "Delete this record?",
        "confirm_clear_all": "Clear all history? This cannot be undone!",
        "history_saved": "Saved to history",
        "history_deleted": "Record deleted",
        "conclusion_text": "Unknown sample \"{}\" is closest to \"{}\" ({}, distance {:.4f}) in MCA space.\n\nTop-3 similar fibers:\n{}\nOverall, this sample most likely belongs to category \"{}\".",
        "conf_high": "High Confidence", "conf_mid": "Medium Confidence", "conf_low": "Low Confidence",
        "conf_high_desc": "Top-1 and Top-2 distances differ clearly. Result is reliable.",
        "conf_mid_desc": "Top-1 and Top-2 are close. Consider additional evidence.",
        "conf_low_desc": "Top candidates are very close. Identification is uncertain — strongly advise combining with fiber dimensions, staining etc.",
        "conf_metric": "Discrimination = (d2 - d1) / d1 = {:.3f}",
        "pdf_warn_missing": "Please install reportlab: pip install reportlab",
        "report_title": "Fiber Identification Report",
        "report_sample": "Sample Name",
        "report_date": "Date",
        "report_method": "Method",
        "report_method_val": "MCA (Multiple Correspondence Analysis) + Benzécri correction",
        "report_section_input": "1. Input Features",
        "report_section_quant": "2. Quantitative Vector",
        "report_section_mca": "3. MCA Scatter Plot",
        "report_section_dist": "4. Distance Ranking (Top-10)",
        "report_section_top3": "5. Top-3 Similar Fibers",
        "report_section_conclusion": "6. Conclusion",
        "report_section_conf": "7. Confidence Level",
        "report_footer": "Generated by FiberQuant V3.0",
        "feature_input_label": "Input Features",
        # ─ Level-2 fine-grained identification ─
        "lv2_panel_title": "🔬 Level-2 Fine ID (Bamboo/Grass/Wood Pulp)",
        "lv2_expand": "▼ Expand",
        "lv2_collapse": "▲ Collapse",
        "lv2_auto_notice": "⚠ Level-1 result falls into the easily-confused bamboo/grass/wood-pulp group. Please supplement the following non-fibrous diagnostic features for fine-grained separation:",
        "lv2_manual_hint": "You may supplement the following non-fibrous diagnostic features for fine-grained separation of the bamboo/grass/wood-pulp group:",
        "lv2_feat_stonecell": "Stone cell (sclereid)",
        "lv2_feat_meshwall": "Mesh-wall cell",
        "lv2_feat_woodray": "Wood ray",
        "lv2_feat_epiderm": "Epidermal cell (serrated)",
        "lv2_btn_run": "🔬 Run Level-2 ID",
        "lv2_btn_clear": "🗑 Clear Level-2",
        "lv2_warn_no_level1": "Please run Level-1 identification first.",
        "lv2_res_title": "Level-2 Identification Result",
        "lv2_res_mca": "Level-2 MCA Dim1×Dim2 (9 fibers: bamboo/grass/wood pulp)",
        "lv2_res_dist": "Level-2 Distance Ranking",
        "lv2_res_conclusion": "Level-2 Conclusion",
        "lv2_conclusion_text": "In Level-2 MCA space, unknown sample \"{}\" is closest to \"{}\" ({}, distance {:.4f}).\nThe sample most likely belongs to category \"{}\".",
        "lv2_note_intra_class": "Note: Level-2 MCA is based on 9 fibers × 20 features (16 morphological + 4 diagnostic). Benzécri-corrected Dim1×Dim2 cumulative inertia ≈ 97%, separating the three categories while preserving within-category individual differences.",
        # Comprehensive conclusion
        "final_conclusion_title": "⭐ Final Identification",
        "final_use_level2": "(Based on Level-2 fine ID — Level-1 result fell in the confusable group)",
        "final_use_level1": "(Based on Level-1 MCA identification)",
        "final_text": "Unknown \"{}\"  →  Closest: \"{}\"   Category: \"{}\"",
        # Report sections
        "report_section_level2": "8. Level-2 Fine ID (Bamboo/Grass/Wood Pulp)",
        "report_section_final": "9. Final Identification",
        "report_lv2_feat": "Level-2 Diagnostic Features",
        "report_lv2_dist": "Level-2 Distance Ranking",
        "history_lv2_badge": "L2",
        "history_lv2_tip": "Level-2 fine ID was run (final conclusion based on Level-2)",
    }
}

# Feature-column labels for display
FEAT_LABELS = {
    "zh": {
        '颜色_红紫系':'红紫系','颜色_黄棕系':'黄棕系','颜色_蓝紫系':'蓝紫系',
        '形态_粗细不均度':'粗细不均度','表面_横节明显度':'横节明显度','细胞腔_明显度':'细胞腔明显度',
        '端部_尖锐':'端部尖锐','端部_钝圆':'端部钝圆','端部_分枝':'端部分枝',
        '纹孔_明显度':'纹孔明显度','分丝帚化_程度':'分丝帚化','球状膨大_有无':'球状膨大',
        '非细胞类杂质_草酸钙':'草酸钙','特征细胞_导管':'导管','特征细胞_筛管':'筛管','胶质膜_明显度':'胶质膜',
    },
    "en": {
        '颜色_红紫系':'Red-Purple','颜色_黄棕系':'Yellow-Brown','颜色_蓝紫系':'Blue-Violet',
        '形态_粗细不均度':'Width Var.','表面_横节明显度':'Cross-nodes','细胞腔_明显度':'Lumen',
        '端部_尖锐':'End-Sharp','端部_钝圆':'End-Blunt','端部_分枝':'End-Branch',
        '纹孔_明显度':'Pits','分丝帚化_程度':'Fibril','球状膨大_有无':'Bulb',
        '非细胞类杂质_草酸钙':'Ca-Oxal.','特征细胞_导管':'Vessel','特征细胞_筛管':'Sieve','胶质膜_明显度':'Pectin',
    }
}

def L(key, lang="zh"):
    "Return an interface label for the requested language."
    return UI_TEXTS.get(lang, UI_TEXTS["zh"]).get(key, key)

def fiber_name_i18n(name, lang="zh"):
    "Return the localized fiber name."
    if lang == "en":
        return FIBER_NAME_EN.get(name, name)
    return name

def category_i18n(cat, lang="zh"):
    "Return the localized class name."
    if lang == "en":
        return CATEGORY_EN.get(cat, cat)
    return cat

def color_name_i18n(name, lang="zh"):
    if lang == "en":
        return COLOR_NAME_EN.get(name, name)
    return name

def feat_label(col, lang="zh"):
    return FEAT_LABELS.get(lang, FEAT_LABELS["zh"]).get(col, col)

# Shared mouse-wheel binding utility
class ScrollHelper:
    "Bind wheel events to the canvas currently under the pointer."
    _active_canvas = None

    @staticmethod
    def bind(canvas):
        def _enter(e):
            ScrollHelper._active_canvas = canvas
            canvas.bind_all("<MouseWheel>", ScrollHelper._on_wheel)
        def _leave(e):
            if ScrollHelper._active_canvas is canvas:
                ScrollHelper._active_canvas = None
        canvas.bind("<Enter>", _enter)
        canvas.bind("<Leave>", _leave)

    @staticmethod
    def _on_wheel(event):
        c = ScrollHelper._active_canvas
        if c and c.winfo_exists():
            steps = int(-event.delta / 120)
            if event.state & 0x0001:
                c.xview_scroll(steps, "units")
            else:
                c.yview_scroll(steps, "units")


def make_scrollable_pane(parent):
    """A vertical-only pane that wraps content to its visible width."""
    host = ttk.Frame(parent)
    host.pack(fill=tk.BOTH, expand=True)
    canvas = tk.Canvas(host, bg="#fff", highlightthickness=0, bd=0,
                       xscrollincrement=24, yscrollincrement=24)
    vertical = ttk.Scrollbar(host, orient=tk.VERTICAL, command=canvas.yview)
    canvas.configure(yscrollcommand=vertical.set)
    canvas.grid(row=0, column=0, sticky="nsew")
    vertical.grid(row=0, column=1, sticky="ns")
    host.rowconfigure(0, weight=1)
    host.columnconfigure(0, weight=1)
    content = tk.Frame(canvas, bg="#fff")
    window_id = canvas.create_window((0, 0), window=content, anchor="nw")

    def sync(_event=None):
        width = max(canvas.winfo_width(), 1)
        if int(float(canvas.itemcget(window_id, "width"))) != width:
            canvas.itemconfigure(window_id, width=width)
        canvas.configure(scrollregion=canvas.bbox("all"))

    content.bind("<Configure>", sync)
    canvas.bind("<Configure>", sync)
    ScrollHelper.bind(canvas)
    return canvas, content, window_id

# Label-offset calculation
def auto_label_offsets(coords_x, coords_y, dist=15):
    "Return (dx, dy, alignment) label offsets. Group nearby points, distribute labels around each group, and offset isolated labels away from their nearest neighbor."
    import math
    pts = np.column_stack([coords_x, coords_y])
    n = len(pts)
    out = [None] * n
    threshold = 0.05  # Distance threshold in the MCA coordinate space.

    # Step 1: assign nearby points to simple greedy clusters.
    assigned = [False] * n
    clusters = []
    for i in range(n):
        if assigned[i]:
            continue
        # Find unassigned points within the threshold of point i.
        cluster = [i]
        for j in range(n):
            if i != j and not assigned[j]:
                d = math.hypot(pts[j, 0] - pts[i, 0], pts[j, 1] - pts[i, 1])
                if d < threshold:
                    cluster.append(j)
        for c in cluster:
            assigned[c] = True
        clusters.append(cluster)

    # Step 2: distribute label directions within each cluster.
    for cluster in clusters:
        k = len(cluster)
        if k == 1:
            # Single point: offset away from the nearest external point.
            ii = cluster[0]
            dd = np.hypot(pts[:, 0] - pts[ii, 0], pts[:, 1] - pts[ii, 1])
            dd[ii] = 1e9
            j = int(dd.argmin())
            ddx = pts[ii, 0] - pts[j, 0]
            ddy = pts[ii, 1] - pts[j, 1]
            if abs(ddx) < 1e-9 and abs(ddy) < 1e-9:
                ang = 0  # Degenerate configuration
            else:
                ang = math.degrees(math.atan2(ddy, ddx))
            rad = math.radians(ang)
            dx = dist * math.cos(rad)
            dy = dist * math.sin(rad)
            out[ii] = (dx, dy, 'left' if dx >= 0 else 'right')
        else:
            # Spread labels around the circle for a multi-point cluster.
            start_angle = 45  # Start at 45 degrees to avoid horizontal and vertical alignment.
            for ci, ii in enumerate(cluster):
                ang = (start_angle + (ci / k) * 360) % 360
                rad = math.radians(ang)
                dx = dist * math.cos(rad)
                dy = dist * math.sin(rad)
                out[ii] = (dx, dy, 'left' if dx >= 0 else 'right')

    return out

# Multiple-color selector
FIBER_COLORS = [
    (1,"棕黄色","#C49A3A","黄棕色系"),(2,"棕褐色","#8B6914","黄棕色系"),
    (3,"棕色","#8B4513","黄棕色系"),(4,"深棕色","#5C3317","黄棕色系"),
    (5,"棕红色","#A0522D","红棕/红色系"),(6,"玫瑰红色","#E8587A","红棕/红色系"),
    (7,"红色","#CC2936","红棕/红色系"),(8,"酒红色","#8B2252","红棕/红色系"),
    (9,"深酒红色","#6B1030","红棕/红色系"),(10,"紫红色","#C71585","紫红色系"),
    (11,"红紫色","#9B1B74","紫红色系"),(12,"棕蓝色","#6B5B7B","蓝紫/蓝色系"),
    (13,"蓝偏棕色","#5D6B8A","蓝紫/蓝色系"),(14,"棕偏蓝紫色","#7B6B8E","蓝紫/蓝色系"),
    (15,"蓝紫色","#6A5ACD","蓝紫/蓝色系"),(16,"蓝色","#4169B0","蓝紫/蓝色系"),
]
COLOR_GROUPS = ["黄棕色系", "红棕/红色系", "紫红色系", "蓝紫/蓝色系"]

def _contrast(hx):
    h = hx.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return "#FFF" if (0.299*r+0.587*g+0.114*b)/255<0.5 else "#2D2D2D"

def colors_to_binary(sel):
    s = "".join(n for _,n,_ in sel)
    return (1 if re.search(r'红|紫',s) else 0, 1 if re.search(r'棕|黄',s) else 0, 1 if re.search(r'蓝|紫',s) else 0)

class FiberColorSelector(tk.Frame):
    def __init__(self, master, on_change=None, width=420, placeholder=None, lang='zh'):
        self._lang = lang
        if placeholder is None:
            placeholder = "Select fiber color..." if lang == 'en' else "请选择纤维颜色..."
        try: super().__init__(master, bg=master["bg"])
        except: super().__init__(master)
        self._on_change = on_change; self._width = width; self._placeholder = placeholder
        self._selected = set(); self._dropdown_visible = False; self._dropdown_win = None; self._gid = None
        self._color_rows = {}
        self._dropdown_canvas = None
        self._bind_job = None
        self._build_trigger()

    def get_selected(self):
        return [(c,n,h) for c,n,h,_ in FIBER_COLORS if c in self._selected]

    def clear(self):
        self._selected.clear(); self._refresh_trigger()
        self._update_dropdown_selection()
        if self._on_change: self._on_change(self.get_selected())

    def _build_trigger(self):
        self._tf = tk.Frame(self, bg="#FFF", highlightbackground="#ccc", highlightthickness=1, cursor="hand2")
        self._tf.pack(fill="x")
        self._tags = tk.Frame(self._tf, bg="#FFF"); self._tags.pack(side="left", fill="both", expand=True, padx=6, pady=5)
        self._arrow = tk.Label(self._tf, text="\u25be", font=("Arial",12), fg="#999", bg="#FFF", cursor="hand2")
        self._arrow.pack(side="right", padx=(0,8))
        self._ph = tk.Label(self._tags, text=self._placeholder, fg="#bbb", bg="#FFF", font=("Microsoft YaHei",9))
        self._ph.pack(side="left", padx=4, pady=3)
        for w in (self._tf, self._tags, self._ph, self._arrow): w.bind("<Button-1>", self._toggle)

    def _refresh_trigger(self):
        for w in self._tags.winfo_children(): w.destroy()
        if not self._selected:
            self._ph = tk.Label(self._tags, text=self._placeholder, fg="#bbb", bg="#FFF", font=("Microsoft YaHei",9))
            self._ph.pack(side="left", padx=4, pady=3); self._ph.bind("<Button-1>", self._toggle)
            return
        for cid,name,hx,_ in FIBER_COLORS:
            if cid not in self._selected: continue
            disp_name = color_name_i18n(name, self._lang)
            tag = tk.Frame(self._tags, bg=hx, padx=5, pady=1); tag.pack(side="left", padx=2, pady=2)
            fg = _contrast(hx)
            tk.Label(tag, text=disp_name, fg=fg, bg=hx, font=("Microsoft YaHei",8)).pack(side="left")
            cb = tk.Label(tag, text=" \u00d7", fg=fg, bg=hx, font=("Arial",9,"bold"), cursor="hand2"); cb.pack(side="left")
            cb.bind("<Button-1>", lambda e,_id=cid: self._remove(_id))

    def _remove(self, cid):
        self._selected.discard(cid); self._refresh_trigger()
        if self._on_change: self._on_change(self.get_selected())
        self._update_dropdown_selection()

    def _toggle(self, e=None):
        if self._dropdown_visible: self._close()
        else: self._open()

    def _open(self):
        self._close()
        self._dropdown_visible = True; self._tf.config(highlightbackground="#6A5ACD", highlightthickness=2); self._arrow.config(text="\u25b4")
        self._dropdown_win = tk.Toplevel(self); self._dropdown_win.overrideredirect(True); self._dropdown_win.attributes("-topmost", True)
        self.update_idletasks()
        x,y = self._tf.winfo_rootx(), self._tf.winfo_rooty()+self._tf.winfo_height()+3
        w = max(self._width, self._tf.winfo_width())
        self._dropdown_win.geometry(f"{w}x360+{x}+{y}")
        outer = tk.Frame(self._dropdown_win, bg="#ccc"); outer.pack(fill="both", expand=True)
        ct = tk.Frame(outer, bg="#FFF"); ct.pack(fill="both", expand=True, padx=1, pady=1)
        tb = tk.Frame(ct, bg="#F5F5F5"); tb.pack(fill="x")
        cnt_label = "Selected" if self._lang == 'en' else "已选"
        clr_label = "Clear" if self._lang == 'en' else "清空"
        self._cnt = tk.Label(tb, text=f"{cnt_label} {len(self._selected)}", fg="#888", bg="#F5F5F5", font=("Microsoft YaHei",9))
        self._cnt.pack(side="left", padx=10, pady=5)
        clr = tk.Label(tb, text=clr_label, fg="#6A5ACD", bg="#F5F5F5", font=("Microsoft YaHei",9), cursor="hand2")
        clr.pack(side="right", padx=10, pady=5); clr.bind("<Button-1>", lambda e: self._clear_all())
        ttk.Separator(ct).pack(fill="x")
        cv = tk.Canvas(ct, bg="#FFF", highlightthickness=0); sb = ttk.Scrollbar(ct, orient="vertical", command=cv.yview)
        self._sf = tk.Frame(cv, bg="#FFF"); self._sf.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0,0), window=self._sf, anchor="nw", width=w-20)
        cv.configure(yscrollcommand=sb.set); cv.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        self._dropdown_canvas = cv
        # A Toplevel binding also receives events from its children. Do not replace
        # or remove the application's global wheel handler when rows change.
        self._dropdown_win.bind("<MouseWheel>", self._on_dropdown_wheel)
        self._rebuild(); self._bind_job = self.after(100, self._bind_g)

    def _on_dropdown_wheel(self, event):
        if self._dropdown_visible and self._dropdown_canvas is not None:
            if self._dropdown_canvas.winfo_exists():
                self._dropdown_canvas.yview_scroll(int(-event.delta / 120), "units")
                return "break"

    def _bind_g(self):
        self._bind_job = None
        if self._dropdown_visible and self._gid is None:
            self._gid = self.winfo_toplevel().bind("<Button-1>", self._on_g, "+")

    def _on_g(self, event):
        if not self._dropdown_visible: return
        try:
            if self._dropdown_win and self._dropdown_win.winfo_exists():
                dx,dy=self._dropdown_win.winfo_rootx(),self._dropdown_win.winfo_rooty()
                if dx<=event.x_root<=dx+self._dropdown_win.winfo_width() and dy<=event.y_root<=dy+self._dropdown_win.winfo_height(): return
            tx,ty=self._tf.winfo_rootx(),self._tf.winfo_rooty()
            if tx<=event.x_root<=tx+self._tf.winfo_width() and ty<=event.y_root<=ty+self._tf.winfo_height(): return
        except: pass
        self._close()

    def _close(self):
        self._dropdown_visible = False; self._tf.config(highlightbackground="#ccc", highlightthickness=1); self._arrow.config(text="\u25be")
        if self._bind_job is not None:
            self.after_cancel(self._bind_job)
            self._bind_job = None
        try:
            if self._gid: self.winfo_toplevel().unbind("<Button-1>", self._gid)
        except: pass
        self._gid = None
        if self._dropdown_win and self._dropdown_win.winfo_exists(): self._dropdown_win.destroy()
        self._dropdown_win = None
        self._dropdown_canvas = None
        self._color_rows = {}

    def _paint_color_row(self, cid, hover=False):
        row, cb, nl, sw = self._color_rows[cid]
        selected = cid in self._selected
        bg = ("#F0EDFF" if selected else "#F5F5F5") if hover else ("#EDE9FF" if selected else "#FFF")
        row.config(bg=bg)
        cb.config(text="\u2611" if selected else "\u2610", fg="#6A5ACD" if selected else "#CCC", bg=bg)
        nl.config(bg=bg, fg="#333" if selected else "#555",
                  font=("Microsoft YaHei",9,"bold" if selected else "normal"))

    def _update_dropdown_selection(self):
        if not self._dropdown_visible or not self._dropdown_win or not self._dropdown_win.winfo_exists():
            return
        for cid in self._color_rows:
            self._paint_color_row(cid)
        cnt_label = "Selected" if self._lang == 'en' else "已选"
        self._cnt.config(text=f"{cnt_label} {len(self._selected)}")

    def _rebuild(self):
        for w in self._sf.winfo_children(): w.destroy()
        self._color_rows = {}
        for group in COLOR_GROUPS:
            disp_group = color_name_i18n(group, self._lang)
            gf = tk.Frame(self._sf, bg="#F5F5F5"); gf.pack(fill="x", pady=(6,1), padx=6)
            tk.Label(gf, text=f"  {disp_group}", fg="#888", bg="#F5F5F5", font=("Microsoft YaHei",9,"bold")).pack(fill="x", padx=4, pady=3)
            for cid,name,hx,grp in FIBER_COLORS:
                if grp!=group: continue
                disp_name = color_name_i18n(name, self._lang)
                sel = cid in self._selected; rbg="#EDE9FF" if sel else "#FFF"
                row=tk.Frame(self._sf,bg=rbg,cursor="hand2"); row.pack(fill="x",padx=6,pady=1)
                cb=tk.Label(row,text="\u2611" if sel else "\u2610",fg="#6A5ACD" if sel else "#CCC",bg=rbg,font=("Arial",13),width=2,cursor="hand2")
                cb.pack(side="left",padx=(6,3),pady=4)
                sw=tk.Frame(row,bg=hx,width=20,height=20,highlightbackground="#ddd",highlightthickness=1)
                sw.pack(side="left",padx=(3,6),pady=4); sw.pack_propagate(False)
                nl=tk.Label(row,text=disp_name,fg="#333" if sel else "#555",bg=rbg,font=("Microsoft YaHei",9,"bold" if sel else "normal"),cursor="hand2")
                nl.pack(side="left",fill="x",expand=True,pady=4)
                self._color_rows[cid] = (row, cb, nl, sw)
                row.bind("<Enter>", lambda e, _id=cid: self._paint_color_row(_id, True))
                row.bind("<Leave>", lambda e, _id=cid: self._paint_color_row(_id))
                for widget in (row, cb, nl, sw):
                    widget.bind("<Button-1>", lambda e, _id=cid: self._tog(_id))
        if hasattr(self,'_cnt'):
            cnt_label = "Selected" if self._lang == 'en' else "已选"
            self._cnt.config(text=f"{cnt_label} {len(self._selected)}")

    def _tog(self,cid):
        if cid in self._selected: self._selected.discard(cid)
        else: self._selected.add(cid)
        self._refresh_trigger(); self._update_dropdown_selection()
        if self._on_change: self._on_change(self.get_selected())
        return "break"

    def _clear_all(self):
        self._selected.clear(); self._refresh_trigger(); self._update_dropdown_selection()
        if self._on_change: self._on_change(self.get_selected())
        return "break"


# Reference descriptions
FIBER_FULL_DATA = {
    "苎麻":{"类别":"韧皮麻类","长度_平均值":"103.0 mm","长度_最大值":"500.0 mm","长度_最小值":"18.0 mm","长宽比":"3377.0","宽度_平均值":"30.5 \u03bcm","宽度_最大值":"65.0 \u03bcm","宽度_最小值":"10.0 \u03bcm","颜色":"棕红、深酒红、紫红色或偏蓝的紫色","纤维形态":"长且宽，粗细差距较大，中间略宽，两端窄细","表面纹理":"明显的横节纹，大部分为较为密集的细横纹","细胞腔":"不明显，稍宽","端部形态":"切断状或散开呈帚状","胶质膜":"未提及","纹孔形态":"未提及","分丝帚化":"明显","球状膨大":"未提及","杂细胞":"未提及","非细胞杂质":"未提及"},
    "大麻":{"类别":"韧皮麻类","长度_平均值":"17.6 mm","长度_最大值":"32.3 mm","长度_最小值":"4.3 mm","长宽比":"902.0","宽度_平均值":"19.5 \u03bcm","宽度_最大值":"34.2 \u03bcm","宽度_最小值":"8.1 \u03bcm","颜色":"红棕色、深酒红或紫红色","纤维形态":"长，粗细差距较大","表面纹理":"明显的横节纹，部分略有加粗","细胞腔":"不明显，几乎不可见","端部形态":"尖细状或钝圆形，或切断状","胶质膜":"未提及","纹孔形态":"未提及","分丝帚化":"大部分呈秃帚状","球状膨大":"未提及","杂细胞":"未提及","非细胞杂质":"未提及"},
    "亚麻":{"类别":"韧皮麻类","长度_平均值":"14.6 mm","长度_最大值":"31.2 mm","长度_最小值":"3.5 mm","长宽比":"802.0","宽度_平均值":"18.2 \u03bcm","宽度_最大值":"40.2 \u03bcm","宽度_最小值":"7.9 \u03bcm","颜色":"玫瑰红色、棕红色或紫红色","纤维形态":"中段较粗，粗细均匀","表面纹理":"明显的横节纹，竹节状","细胞腔":"中部明显，两端极窄","端部形态":"切断端部或尖细","胶质膜":"未提及","纹孔形态":"未提及","分丝帚化":"有","球状膨大":"未提及","杂细胞":"很难观察到","非细胞杂质":"未提及"},
    "大麻槿（红麻）":{"类别":"韧皮麻类","长度_平均值":"2.75 mm","长度_最大值":"9.56 mm","长度_最小值":"0.51 mm","长宽比":"142.0","宽度_平均值":"19.3 \u03bcm","宽度_最大值":"34.4 \u03bcm","宽度_最小值":"9.4 \u03bcm","颜色":"棕黄色、棕红色、红紫色或蓝紫色","纤维形态":"粗细均匀，有一定弯曲","表面纹理":"明显的横节纹，部分加粗凸起","细胞腔":"非常明显","端部形态":"两端尖削，或略有钝圆","胶质膜":"未提及","纹孔形态":"未提及","分丝帚化":"不太容易观察到","球状膨大":"未提及","杂细胞":"无","非细胞杂质":"无"},
    "黄麻":{"类别":"韧皮麻类","长度_平均值":"2.21 mm","长度_最大值":"4.87 mm","长度_最小值":"0.82 mm","长宽比":"131.0","宽度_平均值":"16.9 \u03bcm","宽度_最大值":"28.2 \u03bcm","宽度_最小值":"11.8 \u03bcm","颜色":"棕黄色、棕褐色或棕蓝色","纤维形态":"粗细长短接近，同一根不太均匀","表面纹理":"明显的横节纹，较密集","细胞腔":"非常明显，宽窄不均","端部形态":"两端尖削","胶质膜":"未提及","纹孔形态":"未提及","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"偶有少量薄壁细胞碎片","非细胞杂质":"偶有少量蜡状物"},
    "木芙蓉":{"类别":"韧皮麻类","长度_平均值":"2.03 mm","长度_最大值":"4.72 mm","长度_最小值":"0.86 mm","长宽比":"107.0","宽度_平均值":"18.7 \u03bcm","宽度_最大值":"42.08 \u03bcm","宽度_最小值":"8.55 \u03bcm","颜色":"黄棕色或棕红色","纤维形态":"整体粗细不均","表面纹理":"有横节纹，部分细密","细胞腔":"有明显的细胞腔","端部形态":"两端细尖","胶质膜":"零星可见，非常薄","纹孔形态":"未提及","分丝帚化":"轻微起毛","球状膨大":"未提及","杂细胞":"较为少见","非细胞杂质":"未提及"},
    "构":{"类别":"桑檀皮类","长度_平均值":"7.03 mm","长度_最大值":"10.24 mm","长度_最小值":"0.77 mm","长宽比":"423.0","宽度_平均值":"16.6 \u03bcm","宽度_最大值":"30.2 \u03bcm","宽度_最小值":"7.4 \u03bcm","颜色":"棕红色、酒红色或紫红色","纤维形态":"弯曲柔长，粗细略有不同","表面纹理":"明显的横节纹","细胞腔":"一般看不清，少部分隐约可见","端部形态":"两端尖细，部分分枝状或鹿角状","胶质膜":"200倍以上可见","纹孔形态":"筛管有梯形纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"乳汁管、筛管","非细胞杂质":"较多草酸钙晶体"},
    "楮":{"类别":"桑檀皮类","长度_平均值":"7.52 mm","长度_最大值":"11.05 mm","长度_最小值":"0.89 mm","长宽比":"392.0","宽度_平均值":"19.2 \u03bcm","宽度_最大值":"38.7 \u03bcm","宽度_最小值":"7.9 \u03bcm","颜色":"棕红色、酒红色或紫红色","纤维形态":"平滑匀整，粗细均匀","表面纹理":"横节纹整体偏浅","细胞腔":"宽窄不一，不太明显","端部形态":"尖细状或分枝状","胶质膜":"纤维两端有褶皱状堆积","纹孔形态":"未提及","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"乳汁管、筛管","非细胞杂质":"有草酸钙晶体"},
    "桑":{"类别":"桑檀皮类","长度_平均值":"13.7 mm","长度_最大值":"30.2 mm","长度_最小值":"4.7 mm","长宽比":"652.0","宽度_平均值":"21.0 \u03bcm","宽度_最大值":"40.6 \u03bcm","宽度_最小值":"9.8 \u03bcm","颜色":"棕红色、酒红色或紫红色","纤维形态":"比较平直，表面光滑，粗细均匀","表面纹理":"横节纹浅细稀疏","细胞腔":"未提及","端部形态":"端部尖细或分枝状","胶质膜":"如套筒状","纹孔形态":"筛管有阶梯纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"乳汁管、筛管","非细胞杂质":"草酸钙晶体"},
    "青檀":{"类别":"桑檀皮类","长度_平均值":"3.81 mm","长度_最大值":"7.93 mm","长度_最小值":"0.97 mm","长宽比":"298.0","宽度_平均值":"12.8 \u03bcm","宽度_最大值":"27.1 \u03bcm","宽度_最小值":"7.3 \u03bcm","颜色":"酒红色、红紫色或蓝紫色","纤维形态":"纤长，粗细均匀","表面纹理":"较浅疏的斜向横节纹","细胞腔":"部分可见明显细胞腔","端部形态":"渐细而尖或分枝状","胶质膜":"有，常不易发现","纹孔形态":"筛管有阶梯纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"筛管、薄壁细胞","非细胞杂质":"有草酸钙晶体"},
    "结香（三桠）":{"类别":"瑞香皮类","长度_平均值":"4.6 mm","长度_最大值":"6.3 mm","长度_最小值":"3.2 mm","长宽比":"336.0","宽度_平均值":"22.3 \u03bcm","宽度_最大值":"32.1 \u03bcm","宽度_最小值":"16.1 \u03bcm","颜色":"黄棕色或棕偏蓝紫色","纤维形态":"柔直纤长，中段加宽","表面纹理":"清晰且密集的横节纹","细胞腔":"加宽段宽大而明显","端部形态":"渐细至顶端膨大呈扁桘状","胶质膜":"偶见极薄","纹孔形态":"筛管有纵向纹孔","分丝帚化":"未提及","球状膨大":"有，偶成串珠状","杂细胞":"筛管、薄壁细胞","非细胞杂质":"有草酸钙晶体"},
    "滇结香":{"类别":"瑞香皮类","长度_平均值":"4.8 mm","长度_最大值":"6.7 mm","长度_最小值":"3.9 mm","长宽比":"340.0","宽度_平均值":"20.6 \u03bcm","宽度_最大值":"29.9 \u03bcm","宽度_最小值":"15.2 \u03bcm","颜色":"黄棕色或棕偏蓝紫色","纤维形态":"柔软细长，中段明显鼓起","表面纹理":"清晰而密集的横节纹","细胞腔":"加宽段宽大而明显","端部形态":"扁槌状端部","胶质膜":"偶见极薄","纹孔形态":"筛管有纵向纹孔","分丝帚化":"未提及","球状膨大":"部分纤维会有","杂细胞":"筛管、薄壁细胞","非细胞杂质":"有草酸钙晶体"},
    "土沉香":{"类别":"瑞香皮类","长度_平均值":"3.4 mm","长度_最大值":"4.32 mm","长度_最小值":"2.19 mm","长宽比":"354.0","宽度_平均值":"23.3 \u03bcm","宽度_最大值":"29.5 \u03bcm","宽度_最小值":"17.1 \u03bcm","颜色":"棕黄色或棕蓝色","纤维形态":"中段加宽明显","表面纹理":"非常清晰且密集的横节纹","细胞腔":"粗纤维细胞腔明显","端部形态":"尖细状或钝圆或分枝状","胶质膜":"未提及","纹孔形态":"筛管有纵向纹孔","分丝帚化":"未提及","球状膨大":"长时间润胀后出现","杂细胞":"筛管、薄壁细胞","非细胞杂质":"暂未发现草酸钙晶体"},
    "澜沧荛花":{"类别":"瑞香皮类","长度_平均值":"3.23 mm","长度_最大值":"4.67 mm","长度_最小值":"1.18 mm","长宽比":"351.0","宽度_平均值":"20.2 \u03bcm","宽度_最大值":"30.8 \u03bcm","宽度_最小值":"16.3 \u03bcm","颜色":"棕黄色到蓝紫色","纤维形态":"细软，中段有一定加宽","表面纹理":"横节纹非常细密","细胞腔":"加宽段可见明显扩大","端部形态":"尖细状或钝圆形或分枝状","胶质膜":"未提及","纹孔形态":"未提及","分丝帚化":"未提及","球状膨大":"比较容易出现","杂细胞":"筛管、薄壁细胞","非细胞杂质":"暂未发现草酸钙晶体"},
    "披针叶荛花（菲律宾荛花）":{"类别":"瑞香皮类","长度_平均值":"3.87 mm","长度_最大值":"5.67 mm","长度_最小值":"1.79 mm","长宽比":"490.0","宽度_平均值":"16.5 \u03bcm","宽度_最大值":"26.53 \u03bcm","宽度_最小值":"11.27 \u03bcm","颜色":"棕黄色、棕蓝色到蓝紫色","纤维形态":"纤细柔长，中段有加宽","表面纹理":"明显的横节纹","细胞腔":"加宽段可见","端部形态":"扁棒状，顶端有黑点，形如鱼头","胶质膜":"未提及","纹孔形态":"筛管有成列纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"筛管、薄壁细胞","非细胞杂质":"可见草酸钙晶体"},
    "雁皮（日本雁皮）":{"类别":"瑞香皮类","长度_平均值":"4.3 mm","长度_最大值":"6.58 mm","长度_最小值":"2.17 mm","长宽比":"283.0","宽度_平均值":"28.4 \u03bcm","宽度_最大值":"41.4 \u03bcm","宽度_最小值":"22.6 \u03bcm","颜色":"棕黄色、棕蓝色到蓝紫色","纤维形态":"形态柔软，多弯曲扭结","表面纹理":"明显横节纹，浅细密集","细胞腔":"整段都比较明显","端部形态":"尖头、钝圆或分枝状","胶质膜":"未提及","纹孔形态":"筛管有成列纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"筛管、薄壁细胞","非细胞杂质":"暂未发现草酸钙晶体"},
    "白瑞香（辣构）":{"类别":"瑞香皮类","长度_平均值":"5.3 mm","长度_最大值":"6.8 mm","长度_最小值":"3.7 mm","长宽比":"465.0","宽度_平均值":"17.4 \u03bcm","宽度_最大值":"27.1 \u03bcm","宽度_最小值":"13.3 \u03bcm","颜色":"棕黄色到蓝紫色","纤维形态":"柔软纤长，中段有加宽","表面纹理":"非常明显且密集的横节纹","细胞腔":"中段有明显加宽","端部形态":"钝圆、尖细或分枝状","胶质膜":"未提及","纹孔形态":"筛管有纵向纹孔","分丝帚化":"未提及","球状膨大":"过度润张会出现","杂细胞":"筛管、薄壁细胞","非细胞杂质":"暂未发现草酸钙晶体"},
    "长瓣瑞香":{"类别":"瑞香皮类","长度_平均值":"4.5 mm","长度_最大值":"5.8 mm","长度_最小值":"3.2 mm","长宽比":"441.0","宽度_平均值":"20.9 \u03bcm","宽度_最大值":"28.1 \u03bcm","宽度_最小值":"15.9 \u03bcm","颜色":"棕黄色到蓝紫色","纤维形态":"纤细均匀，中段有不太明显加宽","表面纹理":"横节纹清晰细密","细胞腔":"加宽部分比较清晰","端部形态":"尖细状、扁棒状或分枝状","胶质膜":"未提及","纹孔形态":"筛管有排列整齐的纹孔","分丝帚化":"未提及","球状膨大":"充分润涨会有","杂细胞":"筛管、薄壁细胞","非细胞杂质":"暂未发现草酸钙晶体"},
    "狼毒":{"类别":"瑞香皮类","长度_平均值":"3 mm","长度_最大值":"3.9 mm","长度_最小值":"1.8 mm","长宽比":"303.0","宽度_平均值":"17.9 \u03bcm","宽度_最大值":"22.4 \u03bcm","宽度_最小值":"14.2 \u03bcm","颜色":"棕蓝色到蓝紫色","纤维形态":"纤细柔长，中段明显加宽","表面纹理":"清晰而密集的横节纹","细胞腔":"加宽段明显扩大","端部形态":"尖细、钝圆或分枝状","胶质膜":"未提及","纹孔形态":"筛管有纵向纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"薄壁细胞、筛管","非细胞杂质":"未提及"},
    "紫藤":{"类别":"藤皮类","长度_平均值":"1.66 mm","长度_最大值":"2.41 mm","长度_最小值":"0.98 mm","长宽比":"109.0","宽度_平均值":"15.2 \u03bcm","宽度_最大值":"31.1 \u03bcm","宽度_最小值":"4.79 \u03bcm","颜色":"棕色到蓝紫色","纤维形态":"短细，平滑柔软","表面纹理":"高倍下浅细密集","细胞腔":"大小不一","端部形态":"渐细而尖，尖端略圆","胶质膜":"零星极薄","纹孔形态":"未提及","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"偶见石细胞","非细胞杂质":"未提及"},
    "葛藤":{"类别":"藤皮类","长度_平均值":"1.79 mm","长度_最大值":"2.94 mm","长度_最小值":"1.23 mm","长宽比":"157.0","宽度_平均值":"11.4 \u03bcm","宽度_最大值":"17.76 \u03bcm","宽度_最小值":"5.95 \u03bcm","颜色":"红色到蓝紫色","纤维形态":"非常纤细柔软","表面纹理":"明显的细横节纹","细胞腔":"不太明显","端部形态":"渐细而尖或钝尖状","胶质膜":"可见明显的胶质膜","纹孔形态":"筛管有斜孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"以筛管为主","非细胞杂质":"大量草酸钙晶体"},
    "毛竹":{"类别":"竹类","长度_平均值":"2.02 mm","长度_最大值":"3.87 mm","长度_最小值":"0.6 mm","长宽比":"132.0","宽度_平均值":"15.3 \u03bcm","宽度_最大值":"36.2 \u03bcm","宽度_最小值":"7.7 \u03bcm","颜色":"棕黄色到蓝紫色","纤维形态":"韧性纤维直挺，管胞宽大","表面纹理":"可见细小横节纹","细胞腔":"韧性纤维窄细，管胞宽大","端部形态":"韧性纤维尖细，管胞钝圆或平头","胶质膜":"未提及","纹孔形态":"导管布满长方形纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"薄壁细胞、石细胞、导管","非细胞杂质":"未提及"},
    "苦竹":{"类别":"竹类","长度_平均值":"1.78 mm","长度_最大值":"3.54 mm","长度_最小值":"0.51 mm","长宽比":"129.0","宽度_平均值":"13.8 \u03bcm","宽度_最大值":"32.2 \u03bcm","宽度_最小值":"6.3 \u03bcm","颜色":"棕黄色到蓝紫色","纤维形态":"韧性纤维直挺，管胞宽大","表面纹理":"有横节纹","细胞腔":"韧性纤维窄细，管胞宽大","端部形态":"韧性纤维尖细，管胞圆头状","胶质膜":"未提及","纹孔形态":"导管布满狭缝状纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"薄壁细胞、石细胞、导管","非细胞杂质":"未提及"},
    "慈竹":{"类别":"竹类","长度_平均值":"1.93 mm","长度_最大值":"4.22 mm","长度_最小值":"0.41 mm","长宽比":"118.0","宽度_平均值":"16.4 \u03bcm","宽度_最大值":"35.6 \u03bcm","宽度_最小值":"6.4 \u03bcm","颜色":"深棕色到蓝紫色","纤维形态":"韧性纤维直挺，管胞呈螺旋扭曲","表面纹理":"有横节纹","细胞腔":"韧性纤维窄小，管胞宽大","端部形态":"韧性纤维尖细，管胞钝尖或圆头","胶质膜":"未提及","纹孔形态":"导管纹孔细椭圆形","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"薄壁细胞、导管","非细胞杂质":"未提及"},
    "稻草":{"类别":"草类","长度_平均值":"1.05 mm","长度_最大值":"2.33 mm","长度_最小值":"0.53 mm","长宽比":"118.0","宽度_平均值":"8.9 \u03bcm","宽度_最大值":"12.6 \u03bcm","宽度_最小值":"3.3 \u03bcm","颜色":"蓝偏棕到蓝紫色","纤维形态":"短且细","表面纹理":"有细横节纹","细胞腔":"不明显","端部形态":"两端渐尖","胶质膜":"未提及","纹孔形态":"导管网纹细小","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"大量薄壁细胞、导管和表皮细胞","非细胞杂质":"未提及"},
    "麦草":{"类别":"草类","长度_平均值":"1.42 mm","长度_最大值":"3.01 mm","长度_最小值":"0.51 mm","长宽比":"108.0","宽度_平均值":"13.1 \u03bcm","宽度_最大值":"24.1 \u03bcm","宽度_最小值":"6.7 \u03bcm","颜色":"一般为蓝紫色","纤维形态":"韧性纤维直挺","表面纹理":"有明显横节纹","细胞腔":"韧性纤维窄细，管胞宽大","端部形态":"韧性纤维细而尖，管胞钝尖","胶质膜":"未提及","纹孔形态":"导管网纹细密","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"大量薄壁细胞、导管","非细胞杂质":"未提及"},
    "龙须草（拟金茅）":{"类别":"草类","长度_平均值":"2.11 mm","长度_最大值":"4.73 mm","长度_最小值":"0.56 mm","长宽比":"209.0","宽度_平均值":"10.1 \u03bcm","宽度_最大值":"16.5 \u03bcm","宽度_最小值":"4.6 \u03bcm","颜色":"棕红色到蓝紫色","纤维形态":"细而长","表面纹理":"比较清晰的横节纹","细胞腔":"窄细，常不可见","端部形态":"尖细状","胶质膜":"未提及","纹孔形态":"导管有长方形纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"薄壁细胞、导管和表皮细胞","非细胞杂质":"未提及"},
    "芦苇":{"类别":"草类","长度_平均值":"1.25 mm","长度_最大值":"4.42 mm","长度_最小值":"0.5 mm","长宽比":"119.0","宽度_平均值":"10.5 \u03bcm","宽度_最大值":"28.1 \u03bcm","宽度_最小值":"5.7 \u03bcm","颜色":"蓝偏棕到蓝紫色","纤维形态":"短细","表面纹理":"有细横节纹","细胞腔":"窄细","端部形态":"两端渐尖","胶质膜":"未提及","纹孔形态":"薄壁细胞有细孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"薄壁细胞、导管和表皮细胞","非细胞杂质":"未提及"},
    "蕉麻（马尼拉麻）":{"类别":"叶麻类和籽毛类","长度_平均值":"3.82 mm","长度_最大值":"7.66 mm","长度_最小值":"1.22 mm","长宽比":"195.0","宽度_平均值":"19.6 \u03bcm","宽度_最大值":"30.9 \u03bcm","宽度_最小值":"8.9 \u03bcm","颜色":"棕红色到紫红色","纤维形态":"形态清晰，呈柔软带状","表面纹理":"部分有细密横节纹","细胞腔":"一部分宽大","端部形态":"渐细而尖","胶质膜":"未提及","纹孔形态":"薄壁细胞有细孔","分丝帚化":"打浆度较高时有","球状膨大":"未提及","杂细胞":"薄壁细胞","非细胞杂质":"未提及"},
    "凤梨":{"类别":"叶麻类和籽毛类","长度_平均值":"3.85 mm","长度_最大值":"6.72 mm","长度_最小值":"1.53 mm","长宽比":"535.0","宽度_平均值":"7.2 \u03bcm","宽度_最大值":"9.7 \u03bcm","宽度_最小值":"3.6 \u03bcm","颜色":"酒红色到紫红色","纤维形态":"非常细长，表面平滑","表面纹理":"高倍镜下浅细稀疏横节纹","细胞腔":"稍宽，均匀连续","端部形态":"渐细，多钝尖","胶质膜":"端部常带透明状胶质膜","纹孔形态":"导管有横向细长缝","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"少量薄壁细胞和导管","非细胞杂质":"未提及"},
    "棉":{"类别":"叶麻类和籽毛类","长度_平均值":"18 mm","长度_最大值":"42 mm","长度_最小值":"10 mm","长宽比":"786.0","宽度_平均值":"22.9 \u03bcm","宽度_最大值":"32.8 \u03bcm","宽度_最小值":"8.9 \u03bcm","颜色":"比较标准的酒红色","纤维形态":"不规则螺旋状，天然扭转","表面纹理":"没有明显纹理","细胞腔":"比较明显，宽窄不一","端部形态":"一端连着棉籽外壁","胶质膜":"未提及","纹孔形态":"未提及","分丝帚化":"高度打浆后有","球状膨大":"未提及","杂细胞":"无","非细胞杂质":"无"},
    "杨木":{"类别":"木浆","长度_平均值":"0.95 mm","长度_最大值":"1.23 mm","长度_最小值":"0.62 mm","长宽比":"40.1","宽度_平均值":"23.7 \u03bcm","宽度_最大值":"32.9 \u03bcm","宽度_最小值":"15.7 \u03bcm","颜色":"一般呈蓝色","纤维形态":"长柳叶形或纺锤形","表面纹理":"浅细横节纹，不太明显","细胞腔":"宽大","端部形态":"两端渐细而尖","胶质膜":"未提及","纹孔形态":"导管布满具缘纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"导管和木射线","非细胞杂质":"未提及"},
    "桉木":{"类别":"木浆","长度_平均值":"0.87 mm","长度_最大值":"1.51 mm","长度_最小值":"0.47 mm","长宽比":"59.0","宽度_平均值":"14.8 \u03bcm","宽度_最大值":"22.9 \u03bcm","宽度_最小值":"7.9 \u03bcm","颜色":"以蓝紫为主","纤维形态":"韧形木纤维比较细","表面纹理":"有细横节纹","细胞腔":"韧形木纤维细胞腔清晰","端部形态":"韧形木纤维尖细，管胞钝尖","胶质膜":"未提及","纹孔形态":"导管布满纹孔","分丝帚化":"未提及","球状膨大":"未提及","杂细胞":"木射线和导管","非细胞杂质":"未提及"},
}

# Coded reference data
FEAT_COLS = ['颜色_红紫系','颜色_黄棕系','颜色_蓝紫系','形态_粗细不均度','表面_横节明显度','细胞腔_明显度','端部_尖锐','端部_钝圆','端部_分枝','纹孔_明显度','分丝帚化_程度','球状膨大_有无','非细胞类杂质_草酸钙','特征细胞_导管','特征细胞_筛管','胶质膜_明显度']
QUANT_DATA = [
    ("韧皮麻类","苎麻",[1,1,1,2,2,1,1,1,1,0,2,0,0,0,0,0]),("韧皮麻类","大麻",[1,1,1,2,2,1,1,1,0,0,2,0,0,0,0,0]),("韧皮麻类","亚麻",[1,1,1,0,2,2,1,1,0,0,1,0,0,0,0,0]),("韧皮麻类","大麻槿（红麻）",[1,1,1,1,2,2,1,1,0,0,0,0,0,0,0,0]),("韧皮麻类","黄麻",[0,1,1,1,2,2,1,0,0,0,0,0,0,0,0,0]),("韧皮麻类","木芙蓉",[1,1,0,2,1,2,1,0,0,0,1,0,0,0,0,1]),
    ("桑檀皮类","构",[1,1,1,1,2,1,1,1,1,1,0,0,1,0,1,2]),("桑檀皮类","楮",[1,1,1,0,1,1,1,1,1,0,0,0,1,0,1,1]),("桑檀皮类","桑",[1,1,1,0,1,0,1,1,1,1,0,0,1,0,1,2]),("桑檀皮类","青檀",[1,0,1,0,2,2,1,1,1,1,0,0,1,0,1,1]),
    ("瑞香皮类","结香（三桠）",[1,1,1,1,2,2,1,0,1,1,0,1,1,0,1,1]),("瑞香皮类","滇结香",[1,1,1,2,2,2,1,0,1,1,0,1,1,0,1,1]),("瑞香皮类","土沉香",[0,1,1,2,2,2,1,1,1,1,0,1,0,0,1,0]),("瑞香皮类","澜沧荛花",[1,1,1,1,2,2,1,1,1,0,0,1,0,0,1,0]),("瑞香皮类","披针叶荛花（菲律宾荛花）",[1,1,1,1,2,1,1,1,0,1,0,0,1,0,1,0]),("瑞香皮类","雁皮（日本雁皮）",[1,1,1,1,2,2,1,1,1,1,0,0,0,0,1,0]),("瑞香皮类","白瑞香（辣构）",[1,1,1,1,2,2,1,1,1,1,0,1,0,0,1,0]),("瑞香皮类","长瓣瑞香",[1,1,1,1,2,2,1,0,1,1,0,1,0,0,1,0]),("瑞香皮类","狼毒",[1,1,1,2,2,2,1,1,1,1,0,0,0,0,1,0]),
    ("藤皮类","紫藤",[1,1,1,0,2,1,1,1,0,0,0,0,0,0,0,1]),("藤皮类","葛藤",[1,0,1,0,2,1,1,1,0,1,0,0,1,0,1,2]),
    ("竹类","毛竹",[1,1,1,0,1,2,1,1,0,2,0,0,0,1,0,0]),("竹类","苦竹",[1,1,1,0,1,2,1,1,0,2,0,0,0,1,0,0]),("竹类","慈竹",[1,1,1,1,1,2,1,1,0,2,0,0,0,1,0,0]),
    ("草类","稻草",[1,1,1,0,1,0,1,0,0,2,0,0,0,1,0,0]),("草类","麦草",[1,0,1,0,2,2,1,1,0,1,0,0,0,1,0,0]),("草类","龙须草（拟金茅）",[1,1,1,0,2,0,1,0,0,1,0,0,0,1,0,0]),("草类","芦苇",[1,1,1,0,1,1,1,0,0,1,0,0,0,1,0,0]),
    ("叶麻类和籽毛类","蕉麻（马尼拉麻）",[1,1,1,0,1,2,1,0,0,1,1,0,0,0,0,0]),("叶麻类和籽毛类","凤梨",[1,0,1,0,1,1,1,1,0,1,0,0,0,1,0,1]),("叶麻类和籽毛类","棉",[1,0,0,1,0,2,0,0,0,0,1,0,0,0,0,0]),
    ("木浆","杨木",[0,0,1,0,1,2,1,0,0,2,0,0,0,1,0,0]),("木浆","桉木",[1,0,1,0,1,1,1,1,0,2,0,0,0,1,0,0]),
]

def build_quant_df():
    rows = []
    for cat,name,feats in QUANT_DATA:
        row = {'纤维类别':cat,'纤维名称':name}
        for c,v in zip(FEAT_COLS,feats): row[c]=v
        rows.append(row)
    return pd.DataFrame(rows)

# MCA model
VAR_THR = 0.10
CP = {'韧皮麻类':'#C0392B','桑檀皮类':'#2E86C1','瑞香皮类':'#27AE60','藤皮类':'#8E44AD','竹类':'#D68910','草类':'#16A085','叶麻类和籽毛类':'#E67E22','木浆':'#566573'}
MM = {'韧皮麻类':'o','桑檀皮类':'s','瑞香皮类':'D','藤皮类':'^','竹类':'v','草类':'P','叶麻类和籽毛类':'*','木浆':'X'}

# Local MCA for bamboo, grass and wood pulp.
# Append four diagnostic associated-cell features to the original 16 features.
# The local reference matrix has nine rows and 20 features; corrected Dim1+Dim2 is 97.1%.
LEVEL2_TRIGGER_CATS = ('竹类', '草类', '木浆')
# Four diagnostic associated-cell features used for local comparison.
# Latex tubes and bast-ray cells are constant in this subset and are not included.
LEVEL2_DIAG_COLS = ['石细胞', '网壁细胞', '木射线', '表皮细胞']
# Diagnostic codes for the nine bamboo, grass and wood-pulp references.
LEVEL2_DIAG_DATA = [
    # Reference key, class, sclereids, reticulate-walled cells, wood rays, epidermal cells.
    ('毛竹',           '竹类', 1, 1, 0, 1),
    ('苦竹',           '竹类', 1, 1, 0, 0),
    ('慈竹',           '竹类', 0, 1, 0, 0),
    ('稻草',           '草类', 0, 0, 0, 1),
    ('麦草',           '草类', 0, 0, 0, 1),
    ('龙须草（拟金茅）', '草类', 0, 0, 0, 1),
    ('芦苇',           '草类', 0, 0, 0, 1),
    ('杨木',           '木浆', 0, 0, 1, 0),
    ('桉木',           '木浆', 0, 0, 1, 0),
]
LEVEL2_NAMES = [r[0] for r in LEVEL2_DIAG_DATA]
# The local input has 16 original features plus four diagnostic features.
LEVEL2_FEAT_COLS = FEAT_COLS + LEVEL2_DIAG_COLS

def build_level2_df(df_all=None):
    "Build the nine-reference, 20-feature local matrix: 16 original features and four diagnostic features."
    if df_all is None:
        df_all = build_quant_df()
    df_sub = df_all[df_all['纤维名称'].isin(LEVEL2_NAMES)].copy()
    diag_map = {row[0]: dict(zip(LEVEL2_DIAG_COLS, row[2:])) for row in LEVEL2_DIAG_DATA}
    for c in LEVEL2_DIAG_COLS:
        df_sub[c] = df_sub['纤维名称'].map(lambda n: diag_map[n][c])
    # Preserve LEVEL2_NAMES order for plots and distance tables.
    df_sub = df_sub.set_index('纤维名称').loc[LEVEL2_NAMES].reset_index()
    return df_sub


class MCAModel:
    "MCA with Benzécri correction. The global and local input feature lists can be specified separately."
    def __init__(self, feat_cols=None):
        self.trained = False
        self.FEAT_COLS = feat_cols if feat_cols is not None else FEAT_COLS
    def fit(self,df):
        self.keep=[c for c in self.FEAT_COLS if c in df.columns and df[c].var()>=VAR_THR]
        self.names=df['纤维名称'].values; self.cats=df['纤维类别'].values
        Z=pd.get_dummies(df[self.keep].astype(str),prefix_sep='='); self.dcols=Z.columns.tolist(); J=len(self.keep)
        P=Z.values/Z.values.sum(); r=P.sum(1); c=P.sum(0); self.cm=c
        Dr=np.diag(1/np.sqrt(r)); Dc=np.diag(1/np.sqrt(c)); S=Dr@(P-np.outer(r,c))@Dc
        U,s,Vt=np.linalg.svd(S,full_matrices=False); self.s=s; self.Vt=Vt; self.rc=Dr@U*s
        e=s**2; self.vr=e/e.sum()*100; t=1/J; m=e>t; ve=e[m]
        self.vp=(((J/(J-1))*(ve-t))**2) if m.sum()>=3 else self.vr.copy()
        if m.sum()>=3: self.vp=self.vp/self.vp.sum()*100
        self.trained=True
    def project(self,fd):
        X=pd.DataFrame([{c:fd.get(c,0) for c in self.keep}]); Zn=pd.get_dummies(X.astype(str),prefix_sep='=')
        zv=np.zeros(len(self.dcols))
        for c in Zn.columns:
            if c in self.dcols: zv[self.dcols.index(c)]=Zn[c].values[0]
        fn=zv/len(self.keep); cn=(fn-self.cm)/np.sqrt(self.cm)
        # Use the available dimensions if the local fit has fewer than three.
        k_dims = min(3, len(self.s))
        # Supplementary samples must use the same principal-coordinate scale as reference rows.
        # cn @ V gives row principal coordinates. Dividing again by singular values would
        # produce standard coordinates and prevent exact reference reprojection.
        return np.array([np.dot(cn,self.Vt[k,:]) for k in range(k_dims)])

# History manager
class HistoryManager:
    "Store history records in JSON."
    def __init__(self, filepath):
        self.filepath = filepath
        self.records = self._load()

    def _load(self):
        if not os.path.exists(self.filepath):
            return []
        try:
            with open(self.filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return []

    def _save(self):
        try:
            with open(self.filepath, 'w', encoding='utf-8') as f:
                json.dump(self.records, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存历史失败: {e}")
            return False

    def add(self, record):
        record['id'] = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        record['timestamp'] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.records.insert(0, record)  # Newest records first
        self._save()
        return record['id']

    def delete(self, record_id):
        self.records = [r for r in self.records if r.get('id') != record_id]
        self._save()

    def clear(self):
        self.records = []
        self._save()

    def get(self, record_id):
        for r in self.records:
            if r.get('id') == record_id:
                return r
        return None

    def all(self):
        return self.records

# Distance-gap indicator
def calc_confidence(distances):
    "Return a distance-gap category and metric (d2 - d1) / d1. This is not independently validated identification accuracy."
    if len(distances) < 2:
        return 'high', 999.0
    d1 = distances[0]['MCA距离']
    d2 = distances[1]['MCA距离']
    if d1 < 1e-6:
        return 'high', 999.0
    metric = (d2 - d1) / d1
    if metric >= 0.30:
        return 'high', metric
    elif metric >= 0.10:
        return 'mid', metric
    else:
        return 'low', metric

# PDF report generator
class PDFReporter:
    "Generate the identification report as a PDF."
    def __init__(self, lang='zh'):
        self.lang = lang
        self._cn_font_name = None
        self._register_cn_font()

    def _register_cn_font(self):
        "Register an available font for Chinese PDF text."
        candidates = [
            ('MSYH', r'C:\Windows\Fonts\msyh.ttc'),
            ('MSYH', r'C:\Windows\Fonts\msyh.ttf'),
            ('SimHei', r'C:\Windows\Fonts\simhei.ttf'),
            ('SimSun', r'C:\Windows\Fonts\simsun.ttc'),
            # macOS / Linux fallback
            ('STHeiti', '/System/Library/Fonts/STHeiti Medium.ttc'),
            ('NotoSansCJK', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
        ]
        for name, path in candidates:
            if os.path.exists(path):
                try:
                    pdfmetrics.registerFont(TTFont(name, path))
                    self._cn_font_name = name
                    return
                except Exception:
                    continue
        self._cn_font_name = 'Helvetica'  # fallback

    def _font(self):
        return self._cn_font_name or 'Helvetica'

    def _draw_wrapped(self, c, text, x, y, max_width, font_size, leading=None):
        "Wrap text using estimated character widths."
        if leading is None:
            leading = font_size * 1.4
        c.setFont(self._font(), font_size)
        # Estimate line capacity from character widths, including Chinese characters.
        avg_char_w = font_size * 0.6
        max_chars = int(max_width / avg_char_w)
        lines = []
        for paragraph in text.split('\n'):
            if len(paragraph) <= max_chars:
                lines.append(paragraph)
            else:
                # Simple wrapping
                while len(paragraph) > max_chars:
                    lines.append(paragraph[:max_chars])
                    paragraph = paragraph[max_chars:]
                if paragraph:
                    lines.append(paragraph)
        for line in lines:
            if y < 2*cm:
                c.showPage()
                y = A4[1] - 2*cm
                c.setFont(self._font(), font_size)
            c.drawString(x, y, line)
            y -= leading
        return y

    def _section_title(self, c, text, y):
        "Draw a report section heading."
        if y < 3*cm:
            c.showPage()
            y = A4[1] - 2*cm
        c.setFillColor(rl_colors.HexColor("#2c3e50"))
        c.setFont(self._font(), 13)
        c.drawString(2*cm, y, text)
        c.setStrokeColor(rl_colors.HexColor("#3498db"))
        c.setLineWidth(1.5)
        c.line(2*cm, y - 0.15*cm, A4[0] - 2*cm, y - 0.15*cm)
        c.setFillColor(rl_colors.black)
        return y - 0.7*cm

    def generate(self, output_path, sample_name, feat_dict, distances,
                 mca_fig_path, top3_image_paths, conclusion_text,
                 confidence_level, confidence_desc, confidence_metric,
                 input_features_text,
                 level2_data=None, final_data=None):
        "Generate a PDF report. Optional level2_data contains diagnostic inputs, labels and ranked distances. Optional final_data contains the identification level, display tag, final reference name and class."
        if not REPORTLAB_ENABLED:
            return False, L('pdf_warn_missing', self.lang)

        c = rl_canvas.Canvas(output_path, pagesize=A4)
        page_w, page_h = A4
        margin = 2 * cm
        y = page_h - margin

        # Report title
        c.setFont(self._font(), 18)
        c.setFillColor(rl_colors.HexColor("#1a1a1a"))
        title = L('report_title', self.lang)
        c.drawCentredString(page_w / 2, y, title)
        y -= 0.8 * cm

        # Report metadata
        c.setFont(self._font(), 10)
        c.setFillColor(rl_colors.HexColor("#666"))
        info_lines = [
            f"{L('report_sample', self.lang)}：{sample_name}",
            f"{L('report_date', self.lang)}：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"{L('report_method', self.lang)}：{L('report_method_val', self.lang)}",
        ]
        for line in info_lines:
            c.drawString(margin, y, line)
            y -= 0.5 * cm
        y -= 0.3 * cm
        c.setStrokeColor(rl_colors.HexColor("#dddddd"))
        c.line(margin, y, page_w - margin, y)
        y -= 0.6 * cm

        # 1. Entered features
        y = self._section_title(c, L('report_section_input', self.lang), y)
        c.setFillColor(rl_colors.black)
        y = self._draw_wrapped(c, input_features_text, margin, y, page_w - 2*margin, 9, 0.45*cm)
        y -= 0.4 * cm

        # 2. Coded feature vector
        y = self._section_title(c, L('report_section_quant', self.lang), y)
        c.setFillColor(rl_colors.black)
        # Table layout
        c.setFont(self._font(), 8)
        col_w = (page_w - 2*margin) / 8
        feat_keys = list(feat_dict.keys())
        for row_idx in range(2):
            keys = feat_keys[row_idx*8:(row_idx+1)*8]
            # Header row
            for i, k in enumerate(keys):
                short = feat_label(k, self.lang)
                c.setFillColor(rl_colors.HexColor("#f0f0f0"))
                c.rect(margin + i*col_w, y - 0.5*cm, col_w, 0.5*cm, fill=1, stroke=0)
                c.setFillColor(rl_colors.HexColor("#333"))
                c.drawCentredString(margin + i*col_w + col_w/2, y - 0.35*cm, short[:8])
            y -= 0.5 * cm
            # Value row
            for i, k in enumerate(keys):
                c.setStrokeColor(rl_colors.HexColor("#ddd"))
                c.rect(margin + i*col_w, y - 0.5*cm, col_w, 0.5*cm, fill=0, stroke=1)
                c.setFillColor(rl_colors.HexColor("#2980b9"))
                c.setFont(self._font(), 11)
                c.drawCentredString(margin + i*col_w + col_w/2, y - 0.35*cm, str(feat_dict[k]))
                c.setFont(self._font(), 8)
            y -= 0.7 * cm
        y -= 0.3 * cm

        # 3. MCA plot
        if mca_fig_path and os.path.exists(mca_fig_path):
            y = self._section_title(c, L('report_section_mca', self.lang), y)
            img_w = page_w - 2 * margin
            img_h = img_w * 0.65
            if y - img_h < margin:
                c.showPage()
                y = page_h - margin
                y = self._section_title(c, L('report_section_mca', self.lang), y)
            c.drawImage(mca_fig_path, margin, y - img_h, width=img_w, height=img_h, preserveAspectRatio=True)
            y -= img_h + 0.4 * cm

        # 4. Candidate distances
        if y < 8*cm:
            c.showPage()
            y = page_h - margin
        y = self._section_title(c, L('report_section_dist', self.lang), y)
        c.setFont(self._font(), 9)
        # Table headers
        col_widths = [1.2*cm, 6*cm, 4*cm, 2.5*cm]
        headers = [L('rank', self.lang), L('fiber_name_col', self.lang),
                   L('category_col', self.lang), L('distance_col', self.lang)]
        cx = margin
        for i, h in enumerate(headers):
            c.setFillColor(rl_colors.HexColor("#34495e"))
            c.rect(cx, y - 0.5*cm, col_widths[i], 0.5*cm, fill=1, stroke=0)
            c.setFillColor(rl_colors.white)
            c.drawString(cx + 0.1*cm, y - 0.35*cm, h)
            cx += col_widths[i]
        y -= 0.5 * cm
        # Candidate rows
        for rank, d in enumerate(distances[:10], 1):
            cx = margin
            bg = "#fef5e7" if rank <= 3 else ("#fafafa" if rank % 2 == 0 else "#fff")
            c.setFillColor(rl_colors.HexColor(bg))
            c.rect(margin, y - 0.5*cm, sum(col_widths), 0.5*cm, fill=1, stroke=0)
            c.setFillColor(rl_colors.HexColor("#d35400" if rank <= 3 else "#333"))
            row_data = [str(rank), fiber_name_i18n(d['纤维名称'], self.lang),
                        category_i18n(d['纤维类别'], self.lang), f"{d['MCA距离']:.4f}"]
            for i, val in enumerate(row_data):
                c.drawString(cx + 0.1*cm, y - 0.35*cm, val)
                cx += col_widths[i]
            y -= 0.5 * cm
        y -= 0.3 * cm

        # 5. Top-three reference images
        if top3_image_paths:
            if y < 7*cm:
                c.showPage()
                y = page_h - margin
            y = self._section_title(c, L('report_section_top3', self.lang), y)
            img_w_each = (page_w - 2 * margin - 1*cm) / 3
            img_h_each = img_w_each * 0.7
            cx = margin
            for i, info in enumerate(top3_image_paths):
                d, img_path = info
                if img_path and os.path.exists(img_path):
                    c.drawImage(img_path, cx, y - img_h_each, width=img_w_each, height=img_h_each,
                                preserveAspectRatio=True)
                else:
                    c.setFillColor(rl_colors.HexColor("#f0f0f0"))
                    c.rect(cx, y - img_h_each, img_w_each, img_h_each, fill=1, stroke=0)
                    c.setFillColor(rl_colors.HexColor("#aaa"))
                    c.setFont(self._font(), 9)
                    c.drawCentredString(cx + img_w_each/2, y - img_h_each/2, L('no_fiber_image', self.lang))
                # Labels
                c.setFillColor(rl_colors.HexColor("#2c3e50"))
                c.setFont(self._font(), 9)
                label_y = y - img_h_each - 0.4*cm
                c.drawString(cx, label_y, f"#{i+1} {fiber_name_i18n(d['纤维名称'], self.lang)}")
                c.setFillColor(rl_colors.HexColor("#888"))
                c.setFont(self._font(), 7)
                c.drawString(cx, label_y - 0.35*cm, f"{category_i18n(d['纤维类别'], self.lang)} | {d['MCA距离']:.4f}")
                cx += img_w_each + 0.5*cm
            y -= img_h_each + 1.2 * cm

        # 6. Conclusion
        if y < 4*cm:
            c.showPage()
            y = page_h - margin
        y = self._section_title(c, L('report_section_conclusion', self.lang), y)
        c.setFillColor(rl_colors.black)
        y = self._draw_wrapped(c, conclusion_text, margin, y, page_w - 2*margin, 10, 0.5*cm)
        y -= 0.3 * cm

        # 7. Distance-gap indicator
        if y < 3*cm:
            c.showPage()
            y = page_h - margin
        y = self._section_title(c, L('report_section_conf', self.lang), y)
        conf_color = {'high': '#27ae60', 'mid': '#f39c12', 'low': '#e74c3c'}.get(confidence_level, '#666')
        c.setFillColor(rl_colors.HexColor(conf_color))
        c.setFont(self._font(), 12)
        c.drawString(margin, y, f"● {L('conf_'+confidence_level, self.lang)}")
        y -= 0.5 * cm
        c.setFillColor(rl_colors.black)
        c.setFont(self._font(), 9)
        c.drawString(margin, y, L('conf_metric', self.lang).format(confidence_metric))
        y -= 0.5 * cm
        y = self._draw_wrapped(c, confidence_desc, margin, y, page_w - 2*margin, 9, 0.45*cm)
        y -= 0.3 * cm

        # 8. Level-2 results, when available
        if level2_data:
            if y < 9*cm:
                c.showPage()
                y = page_h - margin
            y = self._section_title(c, L('report_section_level2', self.lang), y)

            # 8.1 Selected diagnostic features
            c.setFillColor(rl_colors.HexColor("#7d6608"))
            c.setFont(self._font(), 10)
            c.drawString(margin, y, L('report_lv2_feat', self.lang))
            y -= 0.5 * cm
            c.setFillColor(rl_colors.black)
            diag_feat = level2_data.get('feat_diag', {})
            diag_labels = level2_data.get('diag_labels', [(k, k) for k in diag_feat])
            diag_parts = []
            for col, lbl in diag_labels:
                mark = "✓" if int(diag_feat.get(col, 0)) == 1 else "—"
                diag_parts.append(f"{lbl}: {mark}")
            diag_text = "   |   ".join(diag_parts)
            y = self._draw_wrapped(c, diag_text, margin, y, page_w - 2*margin, 9, 0.45*cm)
            y -= 0.3 * cm

            # 8.2 Local MCA plot
            lv2_fig = level2_data.get('mca_fig_path')
            if lv2_fig and os.path.exists(lv2_fig):
                img_w = page_w - 2 * margin
                img_h = img_w * 0.62
                if y - img_h < margin:
                    c.showPage()
                    y = page_h - margin
                c.drawImage(lv2_fig, margin, y - img_h, width=img_w, height=img_h,
                            preserveAspectRatio=True)
                y -= img_h + 0.4 * cm

            # 8.3 Level-2 candidate distances, first five
            lv2_dist = level2_data.get('distances', [])
            if lv2_dist:
                if y < 6*cm:
                    c.showPage()
                    y = page_h - margin
                c.setFillColor(rl_colors.HexColor("#7d6608"))
                c.setFont(self._font(), 10)
                c.drawString(margin, y, L('report_lv2_dist', self.lang))
                y -= 0.55 * cm
                c.setFont(self._font(), 9)
                col_widths = [1.2*cm, 6*cm, 4*cm, 2.5*cm]
                headers = [L('rank', self.lang), L('fiber_name_col', self.lang),
                           L('category_col', self.lang), L('distance_col', self.lang)]
                cx = margin
                for i, h in enumerate(headers):
                    c.setFillColor(rl_colors.HexColor("#7d6608"))
                    c.rect(cx, y - 0.5*cm, col_widths[i], 0.5*cm, fill=1, stroke=0)
                    c.setFillColor(rl_colors.white)
                    c.drawString(cx + 0.1*cm, y - 0.35*cm, h)
                    cx += col_widths[i]
                y -= 0.5 * cm
                for rank, d in enumerate(lv2_dist[:5], 1):
                    cx = margin
                    bg = "#fef5e7" if rank <= 3 else ("#fafafa" if rank % 2 == 0 else "#fff")
                    c.setFillColor(rl_colors.HexColor(bg))
                    c.rect(margin, y - 0.5*cm, sum(col_widths), 0.5*cm, fill=1, stroke=0)
                    c.setFillColor(rl_colors.HexColor("#d35400" if rank <= 3 else "#333"))
                    row_data = [str(rank), fiber_name_i18n(d['纤维名称'], self.lang),
                                category_i18n(d['纤维类别'], self.lang), f"{d['MCA距离']:.4f}"]
                    for i, val in enumerate(row_data):
                        c.drawString(cx + 0.1*cm, y - 0.35*cm, val)
                        cx += col_widths[i]
                    y -= 0.5 * cm
                y -= 0.3 * cm

            # 8.4 Local-comparison note
            c.setFillColor(rl_colors.HexColor("#888"))
            y = self._draw_wrapped(c, L('lv2_note_intra_class', self.lang),
                                   margin, y, page_w - 2*margin, 8, 0.4*cm)
            c.setFillColor(rl_colors.black)
            y -= 0.3 * cm

        # 9. Combined identification conclusion
        if final_data:
            if y < 4*cm:
                c.showPage()
                y = page_h - margin
            y = self._section_title(c, L('report_section_final', self.lang), y)
            tag = final_data.get('tag_text', '')
            tag_color = "#cc6600" if final_data.get('use_level2') else "#27ae60"
            c.setFillColor(rl_colors.HexColor(tag_color))
            c.setFont(self._font(), 9)
            y = self._draw_wrapped(c, tag, margin, y, page_w - 2*margin, 9, 0.45*cm)
            y -= 0.1 * cm
            c.setFillColor(rl_colors.HexColor("#1b5e20"))
            c.setFont(self._font(), 12)
            final_body = L('final_text', self.lang).format(
                sample_name,
                fiber_name_i18n(final_data.get('name', ''), self.lang),
                category_i18n(final_data.get('cat', ''), self.lang))
            y = self._draw_wrapped(c, final_body, margin, y, page_w - 2*margin, 12, 0.55*cm)
            c.setFillColor(rl_colors.black)

        # Page footer
        c.setFont(self._font(), 7)
        c.setFillColor(rl_colors.HexColor("#aaa"))
        c.drawCentredString(page_w/2, margin/2, L('report_footer', self.lang))

        c.save()
        return True, output_path

# Main application
class MagnifierControl(tk.Canvas):
    """Compact icon and switch, with keyboard access and a hover-only label."""
    def __init__(self, parent, variable, command, lang):
        super().__init__(parent, width=78, height=30, bg='white', highlightthickness=0,
                         takefocus=True, cursor='arrow')
        self.variable, self.command, self.lang = variable, command, lang
        self.available = False
        self.tip_job = None
        self.tip = None
        self.image_id = self.create_image(0, 0, anchor='nw')
        self.focus_id = self.create_rectangle(1, 1, 76, 28, outline='#93bfe8', state='hidden')
        self.bind('<Button-1>', lambda _e: self.invoke())
        self.bind('<space>', lambda _e: self.invoke())
        self.bind('<Return>', lambda _e: self.invoke())
        self.bind('<Enter>', self._enter)
        self.bind('<Leave>', lambda _e: self._hide_tip())
        self.bind('<FocusIn>', lambda _e: self.itemconfigure(self.focus_id, state='normal'))
        self.bind('<FocusOut>', lambda _e: self.itemconfigure(self.focus_id, state='hidden'))
        self.trace_id = variable.trace_add('write', lambda *_: self.redraw())
        self.bind('<Destroy>', self._destroy)
        self.redraw()

    def _destroy(self, event):
        if event.widget is self:
            self._hide_tip()
            try:
                self.variable.trace_remove('write', self.trace_id)
            except tk.TclError:
                pass

    def set_available(self, available):
        self.available = bool(available)
        self.redraw()

    def invoke(self):
        if self.available:
            self.variable.set(not self.variable.get())
            self.command()
            self._hide_tip()
        return 'break'

    def instate(self, states):
        return ('!disabled' in states and self.available) or ('disabled' in states and not self.available)

    def redraw(self):
        scale = 3
        icon = Image.new('RGB', (78 * scale, 30 * scale), 'white')
        pen = ImageDraw.Draw(icon)
        ink = '#52616f' if self.available else '#c4cbd1'
        pen.ellipse((6*scale, 5*scale, 19*scale, 18*scale), outline=ink, width=2*scale)
        pen.line((17*scale, 17*scale, 24*scale, 24*scale), fill=ink, width=3*scale)
        on = self.variable.get() and self.available
        pen.rounded_rectangle((35*scale, 6*scale, 73*scale, 25*scale), radius=10*scale,
                              fill='#2f80c5' if on else '#cbd3da')
        cx = 63 if on else 45
        pen.ellipse(((cx-7)*scale, 8*scale, (cx+7)*scale, 22*scale), fill='white')
        photo = ImageTk.PhotoImage(icon.resize((78, 30), Image.Resampling.LANCZOS), master=self)
        self.itemconfigure(self.image_id, image=photo)
        self.photo = photo
        self.tag_raise(self.focus_id)

    def _enter(self, _event=None):
        self._hide_tip()
        self.tip_job = self.after(450, self._show_tip)

    def _show_tip(self):
        self.tip_job = None
        if not self.winfo_exists():
            return
        self.tip = tk.Toplevel(self)
        self.tip.overrideredirect(True)
        label = '放大镜' if self.lang == 'zh' else 'Magnifier'
        tk.Label(self.tip, text=label, bg='#f7f9fb', fg='#34495e', font=('Segoe UI', 9),
                 padx=8, pady=5, relief='solid', bd=1).pack()
        self.tip.geometry(f'+{self.winfo_rootx()}+{self.winfo_rooty()+self.winfo_height()+4}')

    def _hide_tip(self):
        if self.tip_job is not None:
            self.after_cancel(self.tip_job)
            self.tip_job = None
        if self.tip is not None:
            self.tip.destroy()
            self.tip = None


class FitChartCanvas(tk.Canvas):
    """Fit the WHOLE original chart into the current viewport, with no cropping."""
    def __init__(self, parent, **kwargs):
        super().__init__(parent, width=1, height=1, bg='white', highlightthickness=0, **kwargs)
        self.figure = None
        self.original = None
        self.photo = None
        self.display_size = (0, 0)
        self.image_id = self.create_image(0, 0, anchor='nw')
        self.magnifier_enabled = tk.BooleanVar(master=self, value=False)
        self.magnification = 2.5
        self.lens_photo = None
        self.lens_bounds = None
        self.lens_side = None
        self.last_pointer = None
        self.pointer_inside = False
        self.hide_job = None
        self.on_layout = None
        self.list_anchor = None
        self.lens_image = self.create_image(0, 0, anchor='nw', state='hidden')
        self.lens_label = self.create_text(0, 0, anchor='ne', font=('Segoe UI', 9), fill='#52616f', state='hidden')
        self.sample_marker = self.create_oval(0, 0, 0, 0, outline='#2f80c5', width=1, state='hidden')
        self.bind('<Configure>', lambda _e: self.redraw())
        self.bind('<Motion>', self.show_lens)
        self.bind('<Enter>', self._enter_chart)
        self.bind('<Leave>', self._leave_chart)
        self.bind('<Destroy>', lambda _e: self._cancel_hide())
        self.bind('<MouseWheel>', self.adjust_magnifier)

    def _cancel_hide(self):
        if self.hide_job is not None:
            self.after_cancel(self.hide_job)
            self.hide_job = None

    def _enter_chart(self, _event=None):
        self.pointer_inside = True
        self._cancel_hide()

    def _leave_chart(self, _event=None):
        self.pointer_inside = False
        self._cancel_hide()
        self.hide_job = self.after(200, self.hide_lens)

    def hide_lens(self):
        self._cancel_hide()
        self.itemconfigure(self.lens_image, state='hidden')
        self.itemconfigure(self.lens_label, state='hidden')
        self.itemconfigure(self.sample_marker, state='hidden')
        self.lens_bounds = None

    def toggle_magnifier(self):
        self.configure(cursor='arrow')
        self.lens_side = None
        if not self.magnifier_enabled.get():
            self.hide_lens()
        elif self.last_pointer is not None and self.pointer_inside:
            self._render_lens(*self.last_pointer)

    def adjust_magnifier(self, event):
        if self.magnifier_enabled.get():
            self.magnification = max(2.0, min(5.0, self.magnification + (0.5 if event.delta > 0 else -0.5)))
            self.show_lens(event)
            return 'break'

    def show_lens(self, event):
        self._enter_chart()
        self.last_pointer = (event.x, event.y)
        self._render_lens(event.x, event.y)

    def _render_lens(self, px, py):
        if not self.magnifier_enabled.get() or self.original is None:
            self.hide_lens()
            return
        iw, ih = self.display_size
        x0, y0 = self.coords(self.image_id)
        if iw < 1 or ih < 1:
            return
        cw, ch = self.winfo_width(), self.winfo_height()
        lw, lh = min(320, cw - 28), min(210, ch - 28)
        if lw < 20 or lh < 20:
            return
        ow, oh = self.original.size
        # Letterbox margins are part of the chart area: sample the nearest image edge.
        sample_x = max(x0, min(x0 + iw - 1, px))
        sample_y = max(y0, min(y0 + ih - 1, py))
        sx, sy = (sample_x - x0) * ow / iw, (sample_y - y0) * oh / ih
        content_w, content_h = max(lw - 12, 1), max(lh - 36, 1)
        crop_w = max(1, min(ow, round(content_w * ow / iw / self.magnification)))
        crop_h = max(1, min(oh, round(content_h * oh / ih / self.magnification)))
        left = max(0, min(ow - crop_w, round(sx - crop_w / 2)))
        top = max(0, min(oh - crop_h, round(sy - crop_h / 2)))
        crop = self.original.crop((left, top, left + crop_w, top + crop_h))
        outer_w, outer_h = lw + 12, lh + 12
        shadow = Image.new('RGBA', (outer_w, outer_h), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle((6, 8, lw+6, lh+8), radius=9, fill=(0, 0, 0, 48))
        card = shadow.filter(ImageFilter.GaussianBlur(3))
        draw = ImageDraw.Draw(card)
        draw.rounded_rectangle((3, 3, lw+3, lh+3), radius=8, fill='white', outline='#bec9d2', width=1)
        draw.rounded_rectangle((4, 4, lw+2, 29), radius=7, fill='#f3f6f8')
        card.paste(crop.resize((content_w, content_h), Image.Resampling.LANCZOS), (9, 33))
        photo = ImageTk.PhotoImage(card, master=self)
        if self.lens_side is None:
            self.lens_side = [-1 if px > cw/2 else 1, -1 if py > ch/2 else 1]
        positions = []
        for axis, (point, extent, limit) in enumerate(((px, outer_w, cw), (py, outer_h, ch))):
            side = self.lens_side[axis]
            value = point + 20 if side == 1 else point - extent - 20
            if not 4 <= value <= limit - extent - 4:
                alternative = point - extent - 20 if side == 1 else point + 20
                if 4 <= alternative <= limit - extent - 4:
                    self.lens_side[axis] = -side
                    value = alternative
            positions.append(max(4, min(limit - extent - 4, value)))
        lx, ly = positions
        self.coords(self.lens_image, lx, ly)
        self.itemconfigure(self.lens_image, image=photo, state='normal')
        self.lens_photo = photo
        self.coords(self.lens_label, lx + lw - 8, ly + 15)
        self.itemconfigure(self.lens_label, text=f'{self.magnification:g}×', state='normal')
        self.coords(self.sample_marker, sample_x-3, sample_y-3, sample_x+3, sample_y+3)
        self.itemconfigure(self.sample_marker, state='normal')
        self.tag_raise(self.sample_marker)
        self.tag_raise(self.lens_image)
        self.tag_raise(self.lens_label)
        self.lens_bounds = (lx, ly, outer_w, outer_h)

    def set_figure(self, figure):
        self.hide_lens()
        self.figure = figure
        self.list_anchor = None
        # Locate the actual Latin-name legend in the exported image, not the window edge.
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        renderer_canvas = FigureCanvasAgg(figure)
        renderer_canvas.draw()
        renderer = renderer_canvas.get_renderer()
        for axis in figure.axes:
            for text in axis.texts:
                if '\n' in text.get_text() and text.get_text().startswith('1. '):
                    bbox = text.get_window_extent(renderer)
                    tight = figure.get_tightbbox(renderer)
                    left = (tight.x0 - .1) * figure.dpi
                    total_w = (tight.width + .2) * figure.dpi
                    self.list_anchor = ((bbox.x0+bbox.x1)/2 - left) / total_w
                    break
        buffer = io.BytesIO()
        figure.savefig(buffer, format='png', dpi=180, bbox_inches='tight', facecolor='white')
        buffer.seek(0)
        with Image.open(buffer) as image:
            self.original = image.convert('RGB')
        self.redraw()

    def clear(self):
        self.hide_lens()
        self.figure = self.original = self.photo = None
        self.display_size = (0, 0)
        self.itemconfigure(self.image_id, image='')

    def redraw(self):
        if self.original is None:
            return
        width, height = self.original.size
        cw, ch = max(self.winfo_width(), 1), max(self.winfo_height(), 1)
        scale = min(max(cw - 8, 1) / width, max(ch - 8, 1) / height)
        iw, ih = max(1, int(width * scale)), max(1, int(height * scale))
        photo = ImageTk.PhotoImage(self.original.resize((iw, ih), Image.Resampling.LANCZOS), master=self)
        self.itemconfigure(self.image_id, image=photo)
        self.photo = photo
        self.coords(self.image_id, max((cw - iw) // 2, 0), max((ch - ih) // 2, 0))
        self.display_size = (iw, ih)
        if self.on_layout is not None:
            self.on_layout()
        if self.magnifier_enabled.get() and self.pointer_inside and self.last_pointer is not None:
            self._render_lens(*self.last_pointer)


class FullChartViewer(tk.Toplevel):
    """View a complete rendering of the existing figure without changing MCA data."""
    def __init__(self, parent, figure, lang, level):
        super().__init__(parent)
        self.lang = lang
        self.title(f"FiberQuant — {'完整图表' if lang == 'zh' else 'Full chart'} — {level}")
        self.geometry("1200x800")
        self.minsize(700, 500)
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", dpi=150, bbox_inches="tight", facecolor="white")
        buffer.seek(0)
        with Image.open(buffer) as image:
            self.original = image.convert("RGB")
        self.zoom = 1.0
        self.fit_mode = True
        self.pending = None
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda _e: self.close())
        toolbar = ttk.Frame(self)
        toolbar.pack(fill=tk.X, padx=6, pady=4)
        labels = ("适应窗口", "原始大小", "放大", "缩小", "关闭") if lang == 'zh' else (
            "Fit to window", "100%", "Zoom in", "Zoom out", "Close")
        commands = (self.fit, self.actual, lambda: self.change_zoom(1.25),
                    lambda: self.change_zoom(0.8), self.close)
        for label, command in zip(labels, commands):
            ttk.Button(toolbar, text=label, command=command).pack(side=tk.LEFT, padx=3)
        self.zoom_text = tk.StringVar()
        ttk.Label(toolbar, textvariable=self.zoom_text).pack(side=tk.LEFT, padx=8)
        container = ttk.Frame(self)
        container.pack(fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(container, bg="#e8e8e8", highlightthickness=0)
        sy = ttk.Scrollbar(container, orient=tk.VERTICAL, command=self.canvas.yview)
        sx = ttk.Scrollbar(container, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.canvas.configure(xscrollcommand=sx.set, yscrollcommand=sy.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        self.image_id = self.canvas.create_image(0, 0, anchor="nw")
        self.canvas.bind("<Configure>", self.schedule_draw)
        ScrollHelper.bind(self.canvas)
        self.canvas.bind("<Control-MouseWheel>", self.wheel_zoom)
        self.after_idle(self.fit)

    def wheel_zoom(self, event):
        self.change_zoom(1.25 if event.delta > 0 else 0.8)
        return "break"

    def fit(self):
        self.fit_mode = True
        self.draw()

    def actual(self):
        self.fit_mode = False
        self.zoom = 1.0
        self.draw()

    def change_zoom(self, factor):
        self.fit_mode = False
        self.zoom = max(0.1, min(3.0, self.zoom * factor))
        self.draw()

    def schedule_draw(self, _event=None):
        if self.pending is not None:
            self.after_cancel(self.pending)
        self.pending = self.after(100, self.draw)

    def draw(self):
        self.pending = None
        w, h = self.original.size
        cw, ch = max(self.canvas.winfo_width(), 1), max(self.canvas.winfo_height(), 1)
        if self.fit_mode:
            self.zoom = min(max(cw - 16, 1) / w, max(ch - 16, 1) / h, 1.0)
        iw, ih = max(1, round(w * self.zoom)), max(1, round(h * self.zoom))
        resized = self.original.resize((iw, ih), Image.Resampling.LANCZOS)
        self.photo = ImageTk.PhotoImage(resized, master=self)
        self.canvas.itemconfigure(self.image_id, image=self.photo)
        self.canvas.coords(self.image_id, max((cw - iw) // 2, 0), max((ch - ih) // 2, 0))
        self.canvas.configure(scrollregion=(0, 0, max(cw, iw), max(ch, ih)))
        self.zoom_text.set(f"{self.zoom:.0%}")

    def close(self):
        if self.pending is not None:
            self.after_cancel(self.pending)
        if ScrollHelper._active_canvas is self.canvas:
            ScrollHelper._active_canvas = None
        self.destroy()


class FiberApp:
    def __init__(self, root):
        self.root = root
        self.lang = 'en'  # English is the default; Chinese remains available from the language button.
        root.title("FiberQuant")
        root.geometry("1280x880")
        root.minsize(1100, 750)
        root.configure(bg="#f0f2f5")

        # Window and taskbar icon
        try:
            icon_path = get_resource_path("fiber_icon_256.png")
            if os.path.exists(icon_path) and PIL_ENABLED:
                _icon_img = Image.open(icon_path)
                self._window_icon = ImageTk.PhotoImage(_icon_img)
                root.iconphoto(True, self._window_icon)
            else:
                # Fallback: try the ICO resource.
                ico_path = get_resource_path("fiber_app.ico")
                if os.path.exists(ico_path):
                    root.iconbitmap(ico_path)
        except Exception:
            pass  # Icon failure must not prevent normal use.

        self.FNT = ("微软雅黑", 10)
        self.FNT_B = ("微软雅黑", 10, "bold")
        self.FNT_S = ("微软雅黑", 9)
        self.FNT_T = ("微软雅黑", 16, "bold")

        st = ttk.Style(); st.theme_use("clam")
        st.configure(".", font=self.FNT, background="#f0f2f5")
        st.configure("TNotebook", background="#f0f2f5")
        st.configure("TNotebook.Tab", font=("微软雅黑", 11, "bold"), padding=[18, 7], background="#dde1e7")
        st.map("TNotebook.Tab", background=[("selected", "#fff")])
        st.configure("TLabelframe", background="#fff", borderwidth=1, relief="solid")
        st.configure("TLabelframe.Label", font=self.FNT_B, foreground="#34495e", background="#fff")
        st.configure("TButton", padding=[10, 4])
        st.configure("Run.TButton", font=("微软雅黑", 11, "bold"), foreground="#fff", background="#2980b9")
        st.map("Run.TButton", background=[("active", "#3498db")])
        st.configure("Lang.TButton", font=("微软雅黑", 10, "bold"), foreground="#fff", background="#16a085")
        st.map("Lang.TButton", background=[("active", "#1abc9c")])

        self.all_names = sorted(FIBER_FULL_DATA.keys())
        self.all_cats = sorted(set(d["类别"] for d in FIBER_FULL_DATA.values()))
        self.all_cats.insert(0, "全部类别")
        self.cur_img = None; self.res_imgs = []

        # History
        self.history = HistoryManager(HISTORY_FILE)
        # Current results for history saving and PDF export.
        self.last_result = None
        # Level-2 state
        self.last_level2_result = None  # Current local results, if computed
        self.lv2_panel_expanded = False  # Whether the local-input panel is expanded

        # Global reference matrix: 33 fibers and 16 input features.
        self.df_q = build_quant_df(); self.mca = MCAModel(); self.mca.fit(self.df_q)
        # Local reference matrix: nine fibers and 20 input features before screening.
        self.df_q_lv2 = build_level2_df(); self.mca_lv2 = MCAModel(feat_cols=LEVEL2_FEAT_COLS); self.mca_lv2.fit(self.df_q_lv2)
        self._ui()

    def t(self, key):
        "Return text for the current interface language."
        return L(key, self.lang)

    def fname(self, name):
        return fiber_name_i18n(name, self.lang)

    def cname(self, cat):
        return category_i18n(cat, self.lang)

    def _ui(self):
        # Header bar
        hdr = tk.Frame(self.root, bg="#2c3e50", height=52); hdr.pack(fill=tk.X)
        hdr.pack_propagate(False)
        self.title_lbl = tk.Label(hdr, text="  " + self.t("banner_title"), font=("微软雅黑", 15, "bold"), fg="#ecf0f1", bg="#2c3e50")
        self.title_lbl.pack(side=tk.LEFT, padx=12)
        # Language button and subtitle
        right_box = tk.Frame(hdr, bg="#2c3e50")
        right_box.pack(side=tk.RIGHT, padx=12)
        self.lang_btn = ttk.Button(right_box, text=self.t("lang_toggle"),
                                    command=self._toggle_lang, style="Lang.TButton", width=4)
        self.lang_btn.pack(side=tk.RIGHT, padx=(8,0))
        self.subtitle_lbl = tk.Label(right_box, text=self.t("subtitle") + "  ",
                                      font=("微软雅黑", 9), fg="#95a5a6", bg="#2c3e50")
        self.subtitle_lbl.pack(side=tk.RIGHT)

        self.nb = ttk.Notebook(self.root); self.nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=(6,0))
        self.tab_q = ttk.Frame(self.nb); self.nb.add(self.tab_q, text=self.t("tab_query")); self._tab1(self.tab_q)
        self.tab_i = ttk.Frame(self.nb); self.nb.add(self.tab_i, text=self.t("tab_identify")); self._tab2(self.tab_i)
        self.tab_h = ttk.Frame(self.nb); self.nb.add(self.tab_h, text=self.t("tab_history")); self._tab3(self.tab_h)

        sb = tk.Frame(self.root, bg="#ecf0f1", height=26); sb.pack(fill=tk.X, side=tk.BOTTOM); sb.pack_propagate(False)
        self.stlbl = tk.Label(sb, text=self.t("ready").format(len(FIBER_FULL_DATA)), font=("Microsoft YaHei",8), fg="#7f8c8d", bg="#ecf0f1", anchor="w")
        self.stlbl.pack(fill=tk.X, padx=8)
        self.nb.bind("<<NotebookTabChanged>>", self._sync_status)
        self._sync_status()

    def _sync_status(self, event=None):
        """Keep the shared status bar consistent with the current page and final result."""
        if not hasattr(self, 'stlbl') or not self.stlbl.winfo_exists():
            return
        selected = self.nb.select()
        if selected == str(self.tab_h):
            text = self.t('history_status').format(len(self.history.all()))
        elif selected == str(self.tab_i) and self.last_result:
            result = self.last_result
            distances = result['distances']
            if distances[0]['纤维类别'] in LEVEL2_TRIGGER_CATS and self.last_level2_result:
                distances = self.last_level2_result['distances']
            top = distances[0]
            text = self.t('id_done').format(
                result['name'], self.fname(top['纤维名称']), self.cname(top['纤维类别']))
        else:
            text = self.t('ready').format(len(FIBER_FULL_DATA))
        self.stlbl.config(text=text)

    def _toggle_lang(self):
        self.lang = 'en' if self.lang == 'zh' else 'zh'
        # Rebuild the localized interface.
        for w in self.root.winfo_children():
            w.destroy()
        self.cur_img = None; self.res_imgs = []
        self._ui()
        # Reload the history view.
        if hasattr(self, '_refresh_history_view'):
            self._refresh_history_view()

    # Tab 1: reference-information query
    def _tab1(self, tab):
        top = ttk.Frame(tab); top.pack(fill=tk.X, padx=8, pady=6)
        ttk.Label(top, text=self.t("category")).pack(side=tk.LEFT)
        # Display the localized class names.
        cats_disp = [self.cname(c) for c in self.all_cats]
        self._cat_disp_to_orig = dict(zip(cats_disp, self.all_cats))
        self.cat_v = tk.StringVar(value=self.cname("全部类别"))
        cb = ttk.Combobox(top, textvariable=self.cat_v, values=cats_disp, state="readonly", width=18)
        cb.pack(side=tk.LEFT, padx=(0,16)); cb.bind("<<ComboboxSelected>>", self._flt)
        ttk.Label(top, text=self.t("search")).pack(side=tk.LEFT)
        self.src_v = tk.StringVar()
        se = ttk.Entry(top, textvariable=self.src_v, width=20); se.pack(side=tk.LEFT); se.bind("<KeyRelease>", self._flt)

        body = ttk.Frame(tab); body.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0,6))
        # Left panel
        lf = ttk.LabelFrame(body, text=self.t("fiber_list"), padding=6); lf.pack(side=tk.LEFT, fill=tk.Y, padx=(0,8))
        ls = ttk.Scrollbar(lf); ls.pack(side=tk.RIGHT, fill=tk.Y)
        self.lb = tk.Listbox(lf, font=self.FNT, yscrollcommand=ls.set, selectmode=tk.SINGLE, bg="#fff", selectbackground="#3498db", selectforeground="#fff", relief=tk.FLAT, bd=0, width=22, activestyle="none")
        self.lb.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); ls.config(command=self.lb.yview)
        self.lb.bind("<<ListboxSelect>>", self._sel)
        # Store original reference keys while displaying translated names.
        self._lb_idx_to_name = {}
        for i, n in enumerate(self.all_names):
            self.lb.insert(tk.END, self.fname(n))
            self._lb_idx_to_name[i] = n
        # Right panel
        rf = ttk.LabelFrame(body, text=self.t("detail_info"), padding=10); rf.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        ds = ttk.Scrollbar(rf); ds.pack(side=tk.RIGHT, fill=tk.Y)
        self.dc = tk.Canvas(rf, yscrollcommand=ds.set, bg="#fff", highlightthickness=0); self.dc.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); ds.config(command=self.dc.yview)
        self.df_ = ttk.Frame(self.dc); self.dw = self.dc.create_window((0,0), window=self.df_, anchor="nw")
        self.dc.bind("<Configure>", lambda e: self.dc.itemconfig(self.dw, width=e.width))
        self.df_.bind("<Configure>", lambda e: self.dc.configure(scrollregion=self.dc.bbox("all")))
        ScrollHelper.bind(self.dc)

    def _flt(self, e=None):
        c_disp = self.cat_v.get()
        c = self._cat_disp_to_orig.get(c_disp, "全部类别")
        k = self.src_v.get().lower()
        self.lb.delete(0, tk.END)
        self._lb_idx_to_name = {}
        idx = 0
        for n in self.all_names:
            disp = self.fname(n)
            if (c == "全部类别" or FIBER_FULL_DATA[n]["类别"] == c) and (k in n.lower() or k in disp.lower()):
                self.lb.insert(tk.END, disp)
                self._lb_idx_to_name[idx] = n
                idx += 1

    def _sel(self, e):
        s = self.lb.curselection()
        if s:
            orig = self._lb_idx_to_name.get(s[0])
            if orig:
                self._show(orig)

    def _ip(self, name):
        if not PIL_ENABLED: return None
        english_stem = re.sub(r"[^a-z0-9]+", "_", FIBER_NAME_EN.get(name, name).lower()).strip("_")
        for stem in (english_stem, name):
            for ext in SUPPORT_FMT:
                p = os.path.join(IMAGE_FOLDER, f"{stem}{ext}")
                if os.path.exists(p): return p
        return None

    def _show(self, name):
        for w in self.df_.winfo_children(): w.destroy()
        self.cur_img = None; d = FIBER_FULL_DATA.get(name,{})
        if not d: return
        # Helper: get description text in current language
        def desc(field_key):
            if self.lang == 'en' and name in FIBER_DESC_EN:
                return FIBER_DESC_EN[name].get(field_key, d.get(field_key, ''))
            return d.get(field_key, '')
        def field_lbl(zh_label):
            if self.lang == 'en':
                return DETAIL_FIELD_LABELS_EN.get(zh_label, zh_label)
            return zh_label
        def dim_lbl(zh_key):
            "Translate dimensional-property labels for the English interface."
            short = zh_key.replace('长度_','').replace('宽度_','')
            if self.lang == 'en':
                return DETAIL_FIELD_LABELS_EN.get(short, short)
            return short
        # Reference title
        hf=tk.Frame(self.df_, bg="#fff"); hf.pack(fill=tk.X, padx=6, pady=(8,4))
        tk.Label(hf, text=self.fname(name), font=("微软雅黑",17,"bold"), fg="#2c3e50", bg="#fff").pack(side=tk.LEFT)
        tk.Label(hf, text=f"  [{self.cname(d['类别'])}]", font=("微软雅黑",11), fg="#3498db", bg="#fff").pack(side=tk.LEFT, padx=8)
        tk.Frame(self.df_, bg="#ddd", height=1).pack(fill=tk.X, padx=6, pady=4)
        # Micrograph
        if PIL_ENABLED:
            ip=self._ip(name); ifr=ttk.LabelFrame(self.df_, text=self.t("micro_image"), padding=10); ifr.pack(fill=tk.X, padx=6, pady=4)
            if ip:
                try:
                    img=Image.open(ip); w,h=img.size; sc=min(MAX_IMG_W/w,MAX_IMG_H/h,1.0)
                    self.cur_img=ImageTk.PhotoImage(img.resize((int(w*sc),int(h*sc)),Image.Resampling.LANCZOS))
                    ttk.Label(ifr,image=self.cur_img).pack()
                except: ttk.Label(ifr,text=self.t("img_load_fail"),foreground="red").pack(pady=10)
            else: ttk.Label(ifr,text=self.t("no_image").format(self.fname(name)),foreground="#aaa",justify="center").pack(pady=16)
        # Dimensions
        sf=ttk.LabelFrame(self.df_,text=self.t("size_props"),padding=10); sf.pack(fill=tk.X,padx=6,pady=4)
        sg=ttk.Frame(sf); sg.pack(fill=tk.X)
        l2=ttk.Frame(sg); l2.pack(side=tk.LEFT,fill=tk.X,expand=True)
        ttk.Label(l2,text=self.t("fiber_length"),font=self.FNT_B).pack(anchor=tk.W,pady=(0,4))
        for k in ['长度_平均值','长度_最大值','长度_最小值','长宽比']:
            ttk.Label(l2,text=f"{dim_lbl(k)}: {d[k]}").pack(anchor=tk.W,pady=1)
        r2=ttk.Frame(sg); r2.pack(side=tk.RIGHT,fill=tk.X,expand=True)
        ttk.Label(r2,text=self.t("fiber_width"),font=self.FNT_B).pack(anchor=tk.W,pady=(0,4))
        for k in ['宽度_平均值','宽度_最大值','宽度_最小值']:
            ttk.Label(r2,text=f"{dim_lbl(k)}: {d[k]}").pack(anchor=tk.W,pady=1)
        # Morphology
        af=ttk.LabelFrame(self.df_,text=self.t("appearance"),padding=10); af.pack(fill=tk.X,padx=6,pady=4)
        appear_fields = [("颜色","颜色"),("纤维形态","纤维形态"),("表面纹理","表面纹理"),("细胞腔","细胞腔"),("端部形态","端部形态")]
        for i,(zh_lbl,key) in enumerate(appear_fields):
            ttk.Label(af,text=f"{field_lbl(zh_lbl)}:",font=self.FNT_B).grid(row=i,column=0,sticky=tk.NW,pady=3)
            ttk.Label(af,text=desc(key),wraplength=600).grid(row=i,column=1,sticky=tk.W,pady=3,padx=(6,0))
        af.columnconfigure(1,weight=1)
        # Other observations
        of=ttk.LabelFrame(self.df_,text=self.t("other_feat"),padding=10); of.pack(fill=tk.X,padx=6,pady=4)
        og=ttk.Frame(of); og.pack(fill=tk.X)
        lc=ttk.Frame(og); lc.pack(side=tk.LEFT,fill=tk.X,expand=True)
        for k in ['胶质膜','纹孔形态','分丝帚化']:
            ttk.Label(lc,text=f"{field_lbl(k)}: {desc(k)}",wraplength=300).pack(anchor=tk.W,pady=2)
        rc=ttk.Frame(og); rc.pack(side=tk.RIGHT,fill=tk.X,expand=True)
        for k in ['球状膨大','杂细胞','非细胞杂质']:
            ttk.Label(rc,text=f"{field_lbl(k)}: {desc(k)}",wraplength=300).pack(anchor=tk.W,pady=2)
        self.df_.update_idletasks(); self.dc.configure(scrollregion=self.dc.bbox("all")); self.dc.yview_moveto(0)

    # Tab 2: unknown-sample identification
    def _tab2(self, tab):
        layout = ttk.Frame(tab)
        layout.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        # A stable input column: no draggable splitter and no horizontal scrolling.
        lf = ttk.Frame(layout, width=330)
        self.input_panel = lf
        lf.pack(side=tk.LEFT, fill=tk.Y)
        lf.pack_propagate(False)
        rf = ttk.Frame(layout)
        rf.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0))

        # Left panel: feature form
        tk.Label(lf, text=self.t("input_features"), font=self.FNT_B, fg="#2c3e50", bg="#f0f2f5", anchor="w").pack(fill=tk.X, padx=4, pady=(6,3))
        fc, self.ff, self.ff_win = make_scrollable_pane(lf)
        self.form_canvas = fc

        r = 0; py = 3; sfg = "#2c3e50"

        # Sample identifier
        tk.Label(self.ff, text=self.t("fiber_name"), font=self.FNT_B, bg="#fff", fg=sfg).grid(row=r, column=0, columnspan=4, sticky=tk.W, padx=10, pady=py)
        r += 1
        self.nm_v = tk.StringVar()
        ttk.Entry(self.ff, textvariable=self.nm_v).grid(row=r, column=0, columnspan=4, sticky=tk.EW, padx=10, pady=py); r+=1

        # Color
        tk.Frame(self.ff, bg="#e8e8e8", height=1).grid(row=r, column=0, columnspan=4, sticky=tk.EW, padx=10, pady=6); r+=1
        tk.Label(self.ff, text=self.t("color_select"), font=self.FNT_B, bg="#fff", fg=sfg).grid(row=r, column=0, columnspan=4, sticky=tk.W, padx=10, pady=(2,3)); r+=1
        cc = tk.Frame(self.ff, bg="#fff"); cc.grid(row=r, column=0, columnspan=4, sticky=tk.EW, padx=10, pady=(0,3))
        self.cs = FiberColorSelector(cc, width=300, lang=self.lang); self.cs.pack(fill=tk.X)
        self.cp_v = tk.StringVar(value=self.t("color_map_prefix").format(0,0,0))
        tk.Label(cc, textvariable=self.cp_v, fg="#999", bg="#fff", font=("Microsoft YaHei",8), wraplength=310, justify=tk.LEFT).pack(anchor=tk.W, pady=(3,0))
        self.cs._on_change = self._cc; r+=1

        self.ov={}; self.bv={}
        ord_opts = (self.t("ord_0"), self.t("ord_1"), self.t("ord_2"))
        bin_opts = (self.t("bin_0"), self.t("bin_1"))
        def _sec(title):
            nonlocal r
            tk.Frame(self.ff,bg="#e8e8e8",height=1).grid(row=r,column=0,columnspan=4,sticky=tk.EW,padx=10,pady=4); r+=1
            tk.Label(self.ff,text=f"\u25cf  {title}",font=self.FNT_B,bg="#fff",fg=sfg).grid(row=r,column=0,columnspan=4,sticky=tk.W,padx=10,pady=(2,3)); r+=1
        def _ord(label, key):
            nonlocal r
            tk.Label(self.ff,text=label,font=self.FNT,bg="#fff").grid(row=r,column=0,columnspan=4,sticky=tk.W,padx=12,pady=(4,1))
            r += 1
            v=tk.IntVar(value=0); self.ov[key]=v
            choices = tk.Frame(self.ff, bg='#fff')
            choices.grid(row=r, column=0, columnspan=4, sticky=tk.W, padx=10, pady=(1,4))
            for i,t in enumerate(ord_opts): ttk.Radiobutton(choices,text=t,variable=v,value=i).pack(side=tk.LEFT,padx=(0,10))
            r+=1
        def _bin(label, key):
            nonlocal r
            row_frame = tk.Frame(self.ff, bg='#fff')
            row_frame.grid(row=r, column=0, columnspan=4, sticky=tk.W, padx=12, pady=py)
            tk.Label(row_frame,text=label,font=self.FNT,bg="#fff",width=16,anchor='w').pack(side=tk.LEFT,padx=(0,8))
            v=tk.IntVar(value=0); self.bv[key]=v
            ttk.Radiobutton(row_frame,text=bin_opts[0],variable=v,value=0).pack(side=tk.LEFT,padx=(0,8))
            ttk.Radiobutton(row_frame,text=bin_opts[1],variable=v,value=1).pack(side=tk.LEFT)
            r+=1

        _sec(self.t("morph_section"))
        _ord(self.t("uneven"),"形态_粗细不均度")
        _ord(self.t("node"),"表面_横节明显度")
        _ord(self.t("lumen"),"细胞腔_明显度")

        _sec(self.t("end_section"))
        self.es=tk.IntVar(value=0); self.eb=tk.IntVar(value=0); self.ebr=tk.IntVar(value=0)
        _bin(self.t("end_sharp"), "__end_sharp__")
        _bin(self.t("end_blunt"), "__end_blunt__")
        _bin(self.t("end_branch"), "__end_branch__")
        # Use dedicated variables for end-shape selection.
        self.es = self.bv.pop("__end_sharp__")
        self.eb = self.bv.pop("__end_blunt__")
        self.ebr = self.bv.pop("__end_branch__")

        _sec(self.t("other_section"))
        _ord(self.t("pit"),"纹孔_明显度")
        _ord(self.t("fibril"),"分丝帚化_程度")
        _ord(self.t("pectin"),"胶质膜_明显度")

        _sec(self.t("associate_section"))
        _bin(self.t("ball"),"球状膨大_有无")
        _bin(self.t("crystal"),"非细胞类杂质_草酸钙")
        _bin(self.t("vessel"),"特征细胞_导管")
        _bin(self.t("sieve"),"特征细胞_筛管")

        self.ff.columnconfigure(0,weight=1)
        self.ff.bind('<Configure>', self._fit_input_panel, add='+')
        self.ff.after_idle(self._fit_input_panel)

        # Right panel: actions and results
        bf = tk.Frame(rf, bg="#f0f2f5"); bf.pack(fill=tk.X, pady=(4,2))
        actions = [("btn_run", self._run), ("btn_save_history", self._save_history),
                   ("btn_export_excel", self._exp), ("btn_export_pdf", self._exp_pdf),
                   ("btn_clear", self._clr)]
        buttons = [ttk.Button(bf, text=self.t(key), command=command,
                             style="Run.TButton" if i == 0 else "TButton")
                   for i, (key, command) in enumerate(actions)]

        def wrap_buttons(event):
            row = col = used = 0
            for button in buttons:
                width = button.winfo_reqwidth() + 8
                if col and used + width > event.width:
                    row += 1
                    col = used = 0
                button.grid(row=row, column=col, padx=3, pady=2, sticky="w")
                used += width
                col += 1
        bf.bind("<Configure>", wrap_buttons)

        self.result_nb = ttk.Notebook(rf)
        self.result_nb.pack(fill=tk.BOTH, expand=True)
        self.overview = ttk.Frame(self.result_nb)
        details = ttk.Frame(self.result_nb)
        self.result_nb.add(self.overview, text='MCA图与结论' if self.lang == 'zh' else 'MCA overview')
        self.result_nb.add(details, text='详细结果' if self.lang == 'zh' else 'Details')
        self.overview_summary = tk.Frame(self.overview, bg='white')
        self.overview_summary.pack(fill=tk.X)
        self.overview_controls = tk.Frame(self.overview, bg='white')
        self.overview_controls.pack(fill=tk.X)
        self.chart_tools = tk.Frame(self.overview, bg='white', height=32)
        self.chart_tools.pack(fill=tk.X)
        self.chart_tools.pack_propagate(False)
        self.chart_switch = tk.Frame(self.chart_tools, bg='white')
        self.chart_switch.pack(side=tk.LEFT)
        self.chart_canvas = FitChartCanvas(self.overview)
        self.chart_canvas.pack(fill=tk.BOTH, expand=True)
        self.magnifier_button = MagnifierControl(self.chart_tools,
            variable=self.chart_canvas.magnifier_enabled,
            command=self.chart_canvas.toggle_magnifier, lang=self.lang)
        self.chart_canvas.on_layout = self._position_magnifier
        self.chart_tools.bind('<Configure>', self._position_magnifier)
        self.chart_level = tk.IntVar(value=1)
        self.charts = {}
        self.chart_canvas.bind('<Double-Button-1>', self._enlarge_chart)
        self.rc, self.rfr, self.rfr_w = make_scrollable_pane(details)
        self.chart_canvas.create_text(12, 18, anchor='nw', tags='hint', fill='#888',
            text='录入特征后点击开始鉴定' if self.lang == 'zh' else 'Enter sample features and click Identify.', font=self.FNT)

        # Initial instruction
        tk.Label(self.rfr, text=self.t("result_placeholder"),
                  font=self.FNT, fg="#aaa", bg="#fff", justify=tk.LEFT, anchor="nw").pack(fill=tk.BOTH, padx=20, pady=30)

    def _fit_input_panel(self, _event=None):
        """Give unused input-column width back to the chart, with balanced gutters."""
        required = 0
        for widget in self.ff.winfo_children():
            info = widget.grid_info()
            if not info:
                continue
            pad_value = info.get('padx', 0)
            pads = pad_value if isinstance(pad_value, (tuple, list)) else widget.tk.splitlist(str(pad_value))
            padding = [widget.winfo_pixels(value) for value in pads]
            padding = sum(padding) if len(padding) == 2 else (2 * padding[0] if padding else 0)
            required = max(required, widget.winfo_reqwidth() + padding)
        scrollbar_width = max((widget.winfo_reqwidth() for widget in self.form_canvas.master.winfo_children()
                               if isinstance(widget, ttk.Scrollbar)), default=15)
        # Very large color multi-selections must not consume the whole window.
        width = min(required + scrollbar_width + 1, 440)
        if int(self.input_panel.cget('width')) != width:
            self.input_panel.configure(width=width)

    def _position_magnifier(self, _event=None):
        """Keep the icon/switch group above the actual species list, with an inset."""
        canvas = self.chart_canvas
        width = self.chart_tools.winfo_width()
        if width < 100:
            return
        iw, _ih = canvas.display_size
        x0, _y0 = canvas.coords(canvas.image_id)
        anchor = canvas.list_anchor if canvas.list_anchor is not None else .88
        center = canvas.winfo_rootx() - self.chart_tools.winfo_rootx() + x0 + iw * anchor
        group_width = 78
        left_limit = self.chart_switch.winfo_reqwidth() + 12 if self.chart_switch.winfo_children() else 12
        right_limit = width - group_width - 12
        x = max(min(left_limit, right_limit), min(right_limit, round(center - group_width/2)))
        self.magnifier_button.place(x=x, y=0, width=group_width, height=30)

    def _cc(self, sel):
        r2,y,b=colors_to_binary(sel)
        self.cp_v.set(self.t("color_map_prefix").format(r2,y,b))

    def _enlarge_chart(self, _event=None):
        figure = self.charts.get(self.chart_level.get())
        if figure is not None:
            FullChartViewer(self.root, figure, self.lang, self.chart_level.get())

    def _show_chart(self, level=None):
        if level is not None:
            self.chart_level.set(level)
        figure = self.charts.get(self.chart_level.get())
        if figure is not None:
            self.chart_canvas.delete('hint')
            self.chart_canvas.set_figure(figure)
            self.magnifier_button.set_available(True)
        for widget in self.chart_switch.winfo_children():
            widget.destroy()
        if len(self.charts) > 1:
            for number in (1, 2):
                label = f'{number}级MCA' if self.lang == 'zh' else f'Level {number} MCA'
                ttk.Radiobutton(self.chart_switch, text=label, variable=self.chart_level,
                                value=number, command=self._show_chart).pack(side=tk.LEFT, padx=8, pady=2)
        self.result_nb.select(self.overview)
        self.chart_tools.after_idle(self._position_magnifier)

    def _feat(self):
        sel=self.cs.get_selected(); r2,y,b=colors_to_binary(sel)
        f={'颜色_红紫系':r2,'颜色_黄棕系':y,'颜色_蓝紫系':b,'端部_尖锐':self.es.get(),'端部_钝圆':self.eb.get(),'端部_分枝':self.ebr.get()}
        for k,v in self.ov.items(): f[k]=v.get()
        for k,v in self.bv.items(): f[k]=v.get()
        return f

    def _clr(self):
        self.nm_v.set(''); self.cs.clear(); self.es.set(0); self.eb.set(0); self.ebr.set(0)
        for v in self.ov.values(): v.set(0)
        for v in self.bv.values(): v.set(0)
        self.cp_v.set(self.t("color_map_prefix").format(0,0,0))

    def _exp(self):
        nm=self.nm_v.get().strip()
        if not nm: messagebox.showwarning(self.t("tip"),self.t("warn_no_name")); return
        f=self._feat(); row={'纤维名称':nm}; row.update(f)
        p=filedialog.asksaveasfilename(defaultextension=".xlsx",filetypes=[("Excel","*.xlsx")],initialfile=f"input_{nm}.xlsx")
        if p: pd.DataFrame([row]).to_excel(p,index=False); messagebox.showinfo(self.t("ok"),self.t("exported_to").format(p))

    def _run(self):
        nm=self.nm_v.get().strip()
        if not nm: messagebox.showwarning(self.t("tip"),self.t("warn_no_name")); return
        feat=self._feat(); nc=self.mca.project(feat)
        ds=[{'纤维名称':self.mca.names[i],'纤维类别':self.mca.cats[i],'MCA距离':np.linalg.norm(nc-self.mca.rc[i,:3])} for i in range(len(self.mca.names))]
        ds.sort(key=lambda x:x['MCA距离'])
        # Distance-gap indicator
        conf_level, conf_metric = calc_confidence(ds)
        # Retain the current results for later actions.
        self.last_result = {'name': nm, 'feat': feat, 'coords': nc.tolist(), 'distances': ds,
                            'conf_level': conf_level, 'conf_metric': conf_metric}
        self._disp(nm,feat,nc,ds,conf_level,conf_metric)
        self._sync_status()

    def _disp(self, uname, feat, nc, ds, conf_level, conf_metric):
        for w in self.rfr.winfo_children(): w.destroy()
        for parent in (self.overview_summary, self.overview_controls, self.chart_switch):
            for w in parent.winfo_children():
                w.destroy()
        self.charts = {}
        self.chart_canvas.clear()
        self.res_imgs = []
        self.last_level2_result = None

        # Combined conclusion at the top of the results view.
        self._build_final_conclusion(uname, ds)

        # Check whether the top candidate enables Level 2.
        top1_cat = ds[0]['纤维类别']
        auto_trigger = (top1_cat in LEVEL2_TRIGGER_CATS)
        self.last_level2_result = None  # Clear previous local results.

        # Show local inputs only when the leading candidate is bamboo, grass or wood pulp.
        if auto_trigger:
            self._build_level2_panel(uname, auto_trigger=True)

        # Global MCA plot remains visible.
        # Chart aspect: 14:9 in English and 12.5:9.5 in Chinese, scaled for the GUI.
        base_w, base_h = (14, 9) if self.lang == 'en' else (12.5, 9.5)
        fig_w, fig_h = gui_figsize(base_w, base_h)
        fig=Figure(figsize=(fig_w,fig_h),dpi=100,facecolor='white'); ax=fig.add_subplot(111)
        ax.set_facecolor('white')
        # Precompute offsets for all 33 reference labels.
        all_x = self.mca.rc[:,0]; all_y = self.mca.rc[:,1]; all_names = self.mca.names; all_cats = self.mca.cats
        # Label spacing follows the paper scripts: 11 in English, 15 in Chinese.
        dist_param = 11 if self.lang == 'en' else 15
        all_offs = auto_label_offsets(all_x, all_y, dist=dist_param)
        for cat in dict.fromkeys(self.mca.cats):
            m=self.mca.cats==cat; xc=self.mca.rc[m,0]; yc=self.mca.rc[m,1]
            co=CP.get(cat,'#333'); mk=MM.get(cat,'o')
            ax.scatter(xc,yc,c=co,marker=mk,s=90,edgecolors='white',linewidths=0.5,label=self.cname(cat),zorder=3)
            if len(xc)>=3:
                cv2=np.cov(xc,yc); ev,evc=np.linalg.eigh(cv2); o=ev.argsort()[::-1]; ev=ev[o]; evc=evc[:,o]
                ax.add_patch(Ellipse(xy=(np.mean(xc),np.mean(yc)),width=2*np.sqrt(max(ev[0],0)*5.991),height=2*np.sqrt(max(ev[1],0)*5.991),angle=np.degrees(np.arctan2(evc[1,0],evc[0,0])),facecolor=co,alpha=0.08,edgecolor=co,linewidth=1.2,linestyle='--'))
        # Chinese plots show names; English global plots use numbered points.
        if self.lang == 'zh':
            for i in range(len(all_names)):
                dx, dy, ha = all_offs[i]
                co = CP.get(all_cats[i], '#333')
                label_text = all_names[i].split('（')[0].split('(')[0].strip()
                ax.annotate(label_text,(all_x[i],all_y[i]),
                            xytext=(dx,dy),textcoords='offset points',fontsize=8.5,color=co,
                            ha=ha,va='center',zorder=4)
            # Chinese legend: automatic position, two columns.
            leg = ax.legend(loc='best', fontsize=10, ncol=2, frameon=True, edgecolor='#ccc',
                            facecolor='#fff', framealpha=0.95)
            leg.set_title('纤维类别', prop={'size': 10})
        else:
            # English global plots use numbers with a scientific-name key on the right.
            order = list(dict.fromkeys(all_cats))
            idx_sorted = [i for ct in order for i in range(len(all_names)) if all_cats[i]==ct]
            num = {i:k+1 for k,i in enumerate(idx_sorted)}
            for i in range(len(all_names)):
                dx, dy, ha = all_offs[i]
                co = CP.get(all_cats[i], '#333')
                ax.annotate(str(num[i]),(all_x[i],all_y[i]),
                            xytext=(dx,dy),textcoords='offset points',fontsize=9,fontweight='bold',
                            color=co,ha=ha,va='center',zorder=4)
            # English legend: upper left, two columns.
            leg = ax.legend(loc='upper left', title='Fiber category', ncol=2, framealpha=0.95,
                            fontsize=9, edgecolor='#ccc')
            # Reference-number and scientific-name key
            lines = '\n'.join(f"{num[i]}. {FIBER_LATIN.get(all_names[i], all_names[i])}" for i in idx_sorted)
            ax.text(1.02, 0.99, lines, transform=ax.transAxes, va='top', ha='left',
                    fontsize=8.5, fontstyle='italic',
                    bbox=dict(boxstyle='round,pad=0.5', facecolor='#fafafa', edgecolor='#ccc'))
        unk_lbl = f"{self.t('unknown')}: {uname}"
        ax.scatter(nc[0],nc[1],c='red',marker='*',s=280,edgecolors='darkred',linewidths=0.8,zorder=10,label=unk_lbl)
        ax.annotate(uname,(nc[0],nc[1]),xytext=(7,7),textcoords='offset points',fontsize=10,fontweight='bold',color='red',zorder=11,
                    bbox=dict(boxstyle='round,pad=0.25',fc='#fff0f0',ec='#e74c3c',lw=0.8))
        vp=self.mca.vp; vr=self.mca.vr
        ax.set_xlabel(f'Dim1 ({vr[0]:.1f}% | Benzecri: {vp[0]:.1f}%)',fontsize=13,fontweight='bold')
        ax.set_ylabel(f'Dim2 ({vr[1]:.1f}% | Benzecri: {vp[1]:.1f}%)',fontsize=13,fontweight='bold')
        ax.axhline(y=0,color='#d0d0d0',linewidth=0.6,zorder=0); ax.axvline(x=0,color='#d0d0d0',linewidth=0.6,zorder=0)
        ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_linewidth(1.0); ax.spines['bottom'].set_color('#444')
        ax.spines['left'].set_linewidth(1.0); ax.spines['left'].set_color('#444')
        ax.tick_params(labelsize=9)
        fig.tight_layout(pad=1.5)
        self._mca_fig_tmp = os.path.join(tempfile.gettempdir(), "fiber_mca_plot.png")
        fig.savefig(self._mca_fig_tmp, dpi=150, bbox_inches='tight', facecolor='white')
        self.charts[1] = fig
        self._show_chart(1)

        # 1. Feature vector
        qf=ttk.LabelFrame(self.rfr,text=self.t("res_feat_vec"),padding=8); qf.pack(fill=tk.X,padx=6,pady=(6,4))
        tv=ttk.Treeview(qf,columns=FEAT_COLS,show="headings",height=2)
        for c in FEAT_COLS:
            s=feat_label(c, self.lang)
            tv.heading(c,text=s); tv.column(c,width=58,anchor=tk.CENTER,minwidth=46)
        tv.insert("",tk.END,values=[feat.get(c,0) for c in FEAT_COLS])
        tvx=ttk.Scrollbar(qf,orient=tk.HORIZONTAL,command=tv.xview); tv.configure(xscrollcommand=tvx.set)
        tv.pack(fill=tk.X); tvx.pack(fill=tk.X)

        # 3. Candidate distances
        df2=ttk.LabelFrame(self.rfr,text=self.t("res_dist"),padding=8); df2.pack(fill=tk.X,padx=6,pady=4)
        dc=("rank","name","cat","dist")
        dtv=ttk.Treeview(df2,columns=dc,show="headings",height=8)
        dtv.heading("rank",text=self.t("rank")); dtv.column("rank",width=45,anchor=tk.CENTER)
        dtv.heading("name",text=self.t("fiber_name_col")); dtv.column("name",width=160)
        dtv.heading("cat",text=self.t("category_col")); dtv.column("cat",width=110)
        dtv.heading("dist",text=self.t("distance_col")); dtv.column("dist",width=90,anchor=tk.CENTER)
        for rk,d in enumerate(ds,1):
            dtv.insert("",tk.END,values=(rk,self.fname(d['纤维名称']),self.cname(d['纤维类别']),f"{d['MCA距离']:.4f}"),tags=('t3' if rk<=3 else '',))
        dtv.tag_configure('t3',background='#fef5e7',foreground='#d35400')
        dts=ttk.Scrollbar(df2,orient=tk.VERTICAL,command=dtv.yview); dtv.configure(yscrollcommand=dts.set)
        dtv.pack(side=tk.LEFT,fill=tk.BOTH,expand=True); dts.pack(side=tk.RIGHT,fill=tk.Y)

        # 4. Reference images
        imf=ttk.LabelFrame(self.rfr,text=self.t("res_top3"),padding=8); imf.pack(fill=tk.X,padx=6,pady=4)
        for rk in range(3):
            d=ds[rk]; sub=tk.Frame(imf,bg="#fff",bd=1,relief="groove"); sub.pack(side=tk.LEFT,fill=tk.BOTH,expand=True,padx=4,pady=4)
            tk.Label(sub,text=f" #{rk+1}  {self.fname(d['纤维名称'])}",font=self.FNT_B,fg=CP.get(d['纤维类别'],'#333'),bg="#fff",anchor="w").pack(fill=tk.X,padx=4,pady=(6,0))
            tk.Label(sub,text=f" {self.cname(d['纤维类别'])}  |  {d['MCA距离']:.4f}",font=("Microsoft YaHei",8),fg="#888",bg="#fff",anchor="w").pack(fill=tk.X,padx=4,pady=(0,4))
            if PIL_ENABLED:
                ip=self._ip(d['纤维名称'])
                if ip:
                    try:
                        img=Image.open(ip); w,h=img.size; sc=min(200/w,150/h,1.0)
                        tk_img=ImageTk.PhotoImage(img.resize((int(w*sc),int(h*sc)),Image.Resampling.LANCZOS))
                        self.res_imgs.append(tk_img); tk.Label(sub,image=tk_img,bg="#fff").pack(padx=4,pady=4)
                    except: tk.Label(sub,text=self.t("img_load_fail"),fg="#ccc",bg="#fff").pack(pady=12)
                else: tk.Label(sub,text=self.t("no_fiber_image"),fg="#ccc",bg="#fff").pack(pady=12)

        # 5. Conclusion
        cf=ttk.LabelFrame(self.rfr,text=self.t("res_conclusion"),padding=10); cf.pack(fill=tk.X,padx=6,pady=4)
        t1=ds[0]; tc=[d['纤维类别'] for d in ds[:3]]; mc=max(set(tc),key=tc.count)
        top3_txt = ""
        for i in range(3):
            d=ds[i]
            top3_txt += f"  {i+1}. {self.fname(d['纤维名称'])}({self.cname(d['纤维类别'])}) — {d['MCA距离']:.4f}\n"
        conc_txt = self.t("conclusion_text").format(
            uname, self.fname(t1['纤维名称']), self.cname(t1['纤维类别']),
            t1['MCA距离'], top3_txt, self.cname(mc))
        tk.Label(cf,text=conc_txt,font=self.FNT,fg="#2c3e50",bg="#fff",wraplength=580,justify=tk.LEFT,anchor="nw").pack(fill=tk.X)

        # 6. Distance-gap indicator
        cof=ttk.LabelFrame(self.rfr,text=self.t("res_confidence"),padding=10); cof.pack(fill=tk.X,padx=6,pady=(4,8))
        conf_colors = {'high':'#27ae60','mid':'#f39c12','low':'#e74c3c'}
        tk.Label(cof,text=f"● {self.t('conf_'+conf_level)}",font=("微软雅黑",12,"bold"),
                 fg=conf_colors.get(conf_level,'#666'),bg="#fff").pack(anchor=tk.W)
        tk.Label(cof,text=self.t("conf_metric").format(conf_metric),
                 font=self.FNT_S,fg="#888",bg="#fff").pack(anchor=tk.W,pady=(2,4))
        tk.Label(cof,text=self.t("conf_"+conf_level+"_desc"),
                 font=self.FNT,fg="#555",bg="#fff",wraplength=560,justify=tk.LEFT).pack(anchor=tk.W)

        self.rfr.update_idletasks()
        self.rc.configure(scrollregion=self.rc.bbox("all"))
        self.rc.yview_moveto(0)

    # Level-2 input panel
    def _build_level2_panel(self, uname, auto_trigger=False):
        "Build the expandable local-identification panel."
        # Highlighted outer frame
        self.lv2_outer = tk.Frame(self.overview_controls, bg="#fef9e7", bd=1, relief="solid")
        self.lv2_outer.pack(fill=tk.X, padx=6, pady=(8,4))

        # Expandable panel header
        hdr = tk.Frame(self.lv2_outer, bg="#f4d03f", cursor="hand2")
        hdr.pack(fill=tk.X)
        self.lv2_title_lbl = tk.Label(hdr, text=self.t("lv2_panel_title"),
                                       font=("微软雅黑", 10, "bold"), fg="#7d6608", bg="#f4d03f",
                                       anchor="w", padx=8, pady=5, cursor="hand2")
        self.lv2_title_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.lv2_toggle_lbl = tk.Label(hdr, text=self.t("lv2_expand"),
                                        font=("微软雅黑", 9), fg="#7d6608", bg="#f4d03f",
                                        padx=10, pady=5, cursor="hand2")
        self.lv2_toggle_lbl.pack(side=tk.RIGHT)
        hdr.bind("<Button-1>", lambda e: self._toggle_lv2_panel())
        self.lv2_title_lbl.bind("<Button-1>", lambda e: self._toggle_lv2_panel())
        self.lv2_toggle_lbl.bind("<Button-1>", lambda e: self._toggle_lv2_panel())

        # Content is initially hidden.
        self.lv2_body = tk.Frame(self.lv2_outer, bg="#fef9e7", padx=10, pady=8)

        # Instructions
        notice_text = self.t("lv2_auto_notice") if auto_trigger else self.t("lv2_manual_hint")
        notice_fg = "#cc6600" if auto_trigger else "#666"
        self.lv2_notice_lbl = tk.Label(self.lv2_body, text=notice_text,
                                        font=("微软雅黑", 9), fg=notice_fg, bg="#fef9e7",
                                        wraplength=620, justify=tk.LEFT, anchor="w")
        self.lv2_notice_lbl.pack(fill=tk.X, pady=(0,8))
        self.lv2_notice_lbl.bind('<Configure>', lambda e: self.lv2_notice_lbl.configure(wraplength=max(100, e.width - 12)))

        # Four binary diagnostic inputs in a two-column grid.
        chk_frame = tk.Frame(self.lv2_body, bg="#fef9e7")
        chk_frame.pack(fill=tk.X, pady=(0,8))
        self.lv2_vars = {}
        feat_labels = [
            ('石细胞', 'lv2_feat_stonecell'),
            ('网壁细胞', 'lv2_feat_meshwall'),
            ('木射线', 'lv2_feat_woodray'),
            ('表皮细胞', 'lv2_feat_epiderm'),
        ]
        for i, (key, lbl_key) in enumerate(feat_labels):
            v = tk.IntVar(value=0)
            self.lv2_vars[key] = v
            r_, c_ = divmod(i, 2)
            cb = tk.Checkbutton(chk_frame, text=self.t(lbl_key), variable=v,
                                font=("微软雅黑", 9), bg="#fef9e7", fg="#333",
                                activebackground="#fef9e7", anchor="w", padx=4)
            cb.grid(row=r_, column=c_, sticky="w", padx=8, pady=3)
        chk_frame.columnconfigure(0, weight=1); chk_frame.columnconfigure(1, weight=1)

        # Action button
        btn_frame = tk.Frame(self.lv2_body, bg="#fef9e7")
        btn_frame.pack(fill=tk.X, pady=(2,4))
        ttk.Button(btn_frame, text=self.t("lv2_btn_run"), command=self._run_level2,
                   style="Run.TButton").pack(side=tk.LEFT, padx=(0,4))
        ttk.Button(btn_frame, text=self.t("lv2_btn_clear"),
                   command=self._clear_level2).pack(side=tk.LEFT, padx=2)

        # Placeholder for local results
        self.lv2_result_frame = tk.Frame(self.rfr, bg="#fff")
        self.lv2_result_frame.pack(fill=tk.X, pady=(4,0))

        # Expand when the trigger is met.
        if auto_trigger:
            self._expand_lv2_panel()
        else:
            self.lv2_panel_expanded = False  # Collapsed state

    def _toggle_lv2_panel(self):
        if self.lv2_panel_expanded:
            self._collapse_lv2_panel()
        else:
            self._expand_lv2_panel()

    def _expand_lv2_panel(self):
        self.lv2_body.pack(fill=tk.X)
        self.lv2_toggle_lbl.config(text=self.t("lv2_collapse"))
        self.lv2_panel_expanded = True
        self.rfr.update_idletasks()
        self.rc.configure(scrollregion=self.rc.bbox("all"))

    def _collapse_lv2_panel(self):
        self.lv2_body.pack_forget()
        self.lv2_toggle_lbl.config(text=self.t("lv2_expand"))
        self.lv2_panel_expanded = False
        self.rfr.update_idletasks()
        self.rc.configure(scrollregion=self.rc.bbox("all"))

    def _clear_level2(self):
        for v in self.lv2_vars.values(): v.set(0)
        for w in self.lv2_result_frame.winfo_children(): w.destroy()
        self.last_level2_result = None
        self.charts.pop(2, None)
        self._show_chart(1)
        # Refresh the combined conclusion when returning to Level 1.
        if self.last_result:
            self._refresh_final_conclusion()
        self.rfr.update_idletasks()
        self.rc.configure(scrollregion=self.rc.bbox("all"))

    def _run_level2(self):
        if not self.last_result:
            messagebox.showwarning(self.t("tip"), self.t("lv2_warn_no_level1"))
            return
        uname = self.last_result['name']
        # Combine the 16 previously entered features with four diagnostic features.
        feat_lv1 = self.last_result['feat']
        feat_lv2_new = {k: v.get() for k, v in self.lv2_vars.items()}
        feat_combined = {**feat_lv1, **feat_lv2_new}
        nc2 = self.mca_lv2.project(feat_combined)
        # Pad available coordinate columns as needed for three-dimensional ranking.
        nc2_full = np.zeros(3); nc2_full[:len(nc2)] = nc2
        rc2 = self.mca_lv2.rc
        ds2 = []
        for i in range(len(self.mca_lv2.names)):
            ref = np.zeros(3); ref[:min(3, rc2.shape[1])] = rc2[i, :min(3, rc2.shape[1])]
            ds2.append({'纤维名称': self.mca_lv2.names[i],
                        '纤维类别': self.mca_lv2.cats[i],
                        'MCA距离': float(np.linalg.norm(nc2_full - ref))})
        ds2.sort(key=lambda x: x['MCA距离'])
        self.last_level2_result = {'feat_diag': feat_lv2_new, 'feat_combined': feat_combined,
                                    'coords': nc2_full.tolist(), 'distances': ds2}
        self._disp_level2(uname, nc2_full, ds2)
        self._refresh_final_conclusion()

    def _disp_level2(self, uname, nc2, ds2):
        for w in self.lv2_result_frame.winfo_children(): w.destroy()

        # Local scatter plot
        # Local chart aspect: 11:9.
        fig = Figure(figsize=gui_figsize(11, 9), dpi=100, facecolor='white')
        ax = fig.add_subplot(111); ax.set_facecolor('white')
        rc2 = self.mca_lv2.rc
        all_x = rc2[:, 0]
        all_y = rc2[:, 1] if rc2.shape[1] > 1 else np.zeros(rc2.shape[0])
        # Local label spacing: 16.
        all_offs = auto_label_offsets(all_x, all_y, dist=16)
        for cat in dict.fromkeys(self.mca_lv2.cats):
            m = self.mca_lv2.cats == cat
            xc = rc2[m, 0]; yc = rc2[m, 1] if rc2.shape[1] > 1 else np.zeros(m.sum())
            co = CP.get(cat, '#333'); mk = MM.get(cat, 'o')
            ax.scatter(xc, yc, c=co, marker=mk, s=110, edgecolors='white', linewidths=0.6,
                       label=self.cname(cat), zorder=3)
            if len(xc) >= 3:
                cv = np.cov(xc, yc); ev, evc = np.linalg.eigh(cv); o = ev.argsort()[::-1]
                ev = ev[o]; evc = evc[:, o]
                ax.add_patch(Ellipse(
                    xy=(np.mean(xc), np.mean(yc)),
                    width=2*np.sqrt(max(ev[0],0)*5.991),
                    height=2*np.sqrt(max(ev[1],0)*5.991),
                    angle=np.degrees(np.arctan2(evc[1,0], evc[0,0])),
                    facecolor=co, alpha=0.10, edgecolor=co, linewidth=1.2, linestyle='--'))
        # Compute offsets for all nine references; preserve bilingual display.
        for i in range(len(self.mca_lv2.names)):
            dx, dy, ha = all_offs[i]
            co = CP.get(self.mca_lv2.cats[i], '#333')
            raw_name = self.mca_lv2.names[i]
            if self.lang == 'zh':
                label_text = raw_name.split('（')[0].split('(')[0].strip()
                ax.annotate(label_text, (all_x[i], all_y[i]),
                            xytext=(dx, dy), textcoords='offset points',
                            fontsize=11, color=co, ha=ha, va='center', zorder=4)
            else:
                ax.annotate(FIBER_LATIN.get(raw_name, raw_name), (all_x[i], all_y[i]),
                            xytext=(dx, dy), textcoords='offset points',
                            fontsize=11, fontstyle='italic', color=co, ha=ha, va='center', zorder=4)
        ax.scatter(nc2[0], nc2[1], c='red', marker='*', s=320, edgecolors='darkred',
                   linewidths=0.8, zorder=10, label=f"{self.t('unknown')}: {uname}")
        ax.annotate(uname, (nc2[0], nc2[1]), xytext=(8, 8), textcoords='offset points',
                    fontsize=11, fontweight='bold', color='red', zorder=11,
                    bbox=dict(boxstyle='round,pad=0.25', fc='#fff0f0', ec='#e74c3c', lw=0.8))
        vp = self.mca_lv2.vp; vr = self.mca_lv2.vr
        ax.set_xlabel(f'Dim1 ({vr[0]:.1f}% | Benzecri: {vp[0]:.1f}%)', fontsize=13, fontweight='bold')
        ax.set_ylabel(f'Dim2 ({vr[1]:.1f}% | Benzecri: {vp[1]:.1f}%)' if len(vr) > 1 else 'Dim2', fontsize=13, fontweight='bold')
        ax.axhline(y=0, color='#d0d0d0', linewidth=0.6, zorder=0)
        ax.axvline(x=0, color='#d0d0d0', linewidth=0.6, zorder=0)
        ax.margins(x=0.14, y=0.14)
        ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_linewidth(1.0); ax.spines['bottom'].set_color('#444')
        ax.spines['left'].set_linewidth(1.0); ax.spines['left'].set_color('#444')
        ax.tick_params(labelsize=9)
        leg = ax.legend(loc='lower left', fontsize=11, frameon=True, edgecolor='#ccc', facecolor='#fff',
                  framealpha=0.95, markerscale=0.85,
                  title=('纤维类别' if self.lang == 'zh' else 'Fiber category'))
        if leg.get_title():
            leg.get_title().set_fontsize(11)
        fig.tight_layout(pad=1.2)
        self._lv2_fig_tmp = os.path.join(tempfile.gettempdir(), "fiber_mca_lv2_plot.png")
        fig.savefig(self._lv2_fig_tmp, dpi=150, bbox_inches='tight', facecolor='white')
        self.charts[2] = fig

        # Local candidate distances
        df2 = ttk.LabelFrame(self.lv2_result_frame, text=self.t("lv2_res_dist"), padding=8)
        df2.pack(fill=tk.X, pady=4)
        dc = ("rank", "name", "cat", "dist")
        dtv = ttk.Treeview(df2, columns=dc, show="headings", height=9)
        dtv.heading("rank", text=self.t("rank")); dtv.column("rank", width=45, anchor=tk.CENTER)
        dtv.heading("name", text=self.t("fiber_name_col")); dtv.column("name", width=140)
        dtv.heading("cat", text=self.t("category_col")); dtv.column("cat", width=100)
        dtv.heading("dist", text=self.t("distance_col")); dtv.column("dist", width=90, anchor=tk.CENTER)
        for rk, d in enumerate(ds2, 1):
            dtv.insert("", tk.END, values=(rk, self.fname(d['纤维名称']),
                                            self.cname(d['纤维类别']),
                                            f"{d['MCA距离']:.4f}"),
                       tags=('t3' if rk <= 3 else '',))
        dtv.tag_configure('t3', background='#fef5e7', foreground='#d35400')
        dtv.pack(fill=tk.X)

        # Level-2 conclusion
        t1 = ds2[0]
        cf = ttk.LabelFrame(self.lv2_result_frame, text=self.t("lv2_res_conclusion"), padding=10)
        cf.pack(fill=tk.X, pady=4)
        conc_txt = self.t("lv2_conclusion_text").format(
            uname, self.fname(t1['纤维名称']), self.cname(t1['纤维类别']),
            t1['MCA距离'], self.cname(t1['纤维类别']))
        tk.Label(cf, text=conc_txt, font=self.FNT, fg="#2c3e50", bg="#fff",
                 wraplength=580, justify=tk.LEFT, anchor="nw").pack(fill=tk.X)
        tk.Label(cf, text=self.t("lv2_note_intra_class"),
                 font=("微软雅黑", 8), fg="#888", bg="#fff",
                 wraplength=580, justify=tk.LEFT, anchor="nw").pack(fill=tk.X, pady=(4, 0))
        self._collapse_lv2_panel()
        self._show_chart(2)

    # Combined conclusion
    def _build_final_conclusion(self, uname, ds):
        "Build the combined-conclusion panel."
        self.final_frame = tk.Frame(self.overview_summary, bg="#e8f5e9", bd=1, relief="solid")
        self.final_frame.pack(fill=tk.X, padx=4, pady=(4, 6))
        self._refresh_final_conclusion()

    def _refresh_final_conclusion(self):
        "Refresh the final conclusion from the current global/local state."
        if not hasattr(self, 'final_frame') or not self.final_frame.winfo_exists():
            return
        for w in self.final_frame.winfo_children(): w.destroy()
        if not self.last_result: return
        uname = self.last_result['name']
        ds = self.last_result['distances']
        top1_cat = ds[0]['纤维类别']
        use_lv2 = (top1_cat in LEVEL2_TRIGGER_CATS) and (self.last_level2_result is not None)
        if use_lv2:
            d = self.last_level2_result['distances'][0]
            tag_text = self.t("final_use_level2"); tag_fg = "#cc6600"
        else:
            d = ds[0]
            tag_text = self.t("final_use_level1"); tag_fg = "#27ae60"
        # Section title
        title = self.t('final_conclusion_title') + ('  ·  二级' if use_lv2 else '  ·  一级') if self.lang == 'zh' else (
            self.t('final_conclusion_title') + ('  ·  Level 2' if use_lv2 else '  ·  Level 1'))
        tk.Label(self.final_frame, text=title,
                 font=self.FNT_B, fg="#1b5e20", bg="#e8f5e9",
                 anchor="w", padx=10).pack(fill=tk.X, pady=(5, 1))
        # Conclusion text
        body = self.t("final_text").format(uname, self.fname(d['纤维名称']), self.cname(d['纤维类别']))
        label = tk.Label(self.final_frame, text=body, font=self.FNT_B, fg="#1b5e20", bg="#e8f5e9",
                         anchor="w", padx=10, wraplength=620, justify=tk.LEFT)
        label.pack(fill=tk.X, pady=(2, 5))
        label.bind('<Configure>', lambda e: label.configure(wraplength=max(100, e.width - 24)))
        self._sync_status()

    # Save history
    def _save_history(self):
        if not self.last_result:
            messagebox.showwarning(self.t("tip"), self.t("warn_no_name"))
            return
        r = self.last_result
        record = {
            'sample_name': r['name'],
            'features': r['feat'],
            'top1_name': r['distances'][0]['纤维名称'],
            'top1_cat': r['distances'][0]['纤维类别'],
            'top1_dist': round(r['distances'][0]['MCA距离'], 4),
            'top3': [{'name':d['纤维名称'],'cat':d['纤维类别'],'dist':round(d['MCA距离'],4)} for d in r['distances'][:3]],
            'conf_level': r['conf_level'],
            'conf_metric': round(r['conf_metric'], 4),
        }
        # Include local results when Level 2 has been run.
        top1_cat = r['distances'][0]['纤维类别']
        if self.last_level2_result is not None:
            lv2 = self.last_level2_result
            lv2_d = lv2.get('distances', [])
            record['level2'] = {
                'feat_diag': lv2.get('feat_diag', {}),
                'lv2_top1_name': lv2_d[0]['纤维名称'] if lv2_d else '',
                'lv2_top1_cat': lv2_d[0]['纤维类别'] if lv2_d else '',
                'lv2_top1_dist': round(lv2_d[0]['MCA距离'], 4) if lv2_d else None,
                'lv2_top3': [{'name':d['纤维名称'],'cat':d['纤维类别'],'dist':round(d['MCA距离'],4)} for d in lv2_d[:3]],
            }
            use_lv2 = (top1_cat in LEVEL2_TRIGGER_CATS)
            record['final_use_level2'] = use_lv2
            if use_lv2 and lv2_d:
                record['final_name'] = lv2_d[0]['纤维名称']
                record['final_cat'] = lv2_d[0]['纤维类别']
            else:
                record['final_name'] = r['distances'][0]['纤维名称']
                record['final_cat'] = r['distances'][0]['纤维类别']
        else:
            record['final_use_level2'] = False
            record['final_name'] = r['distances'][0]['纤维名称']
            record['final_cat'] = r['distances'][0]['纤维类别']
        self.history.add(record)
        messagebox.showinfo(self.t("ok"), self.t("history_saved"))
        if hasattr(self, '_hist_canvas'):
            self._refresh_history_view()

    # Export PDF
    def _exp_pdf(self):
        if not self.last_result:
            messagebox.showwarning(self.t("tip"), self.t("warn_no_name"))
            return
        if not REPORTLAB_ENABLED:
            messagebox.showwarning(self.t("tip"), self.t("pdf_warn_missing"))
            return

        r = self.last_result
        nm = r['name']
        p = filedialog.asksaveasfilename(defaultextension=".pdf",
                                         filetypes=[("PDF","*.pdf")],
                                         initialfile=f"report_{nm}.pdf")
        if not p:
            return

        # Prepare report data.
        ds = r['distances']
        feat = r['feat']
        conf_level = r['conf_level']
        conf_metric = r['conf_metric']
        t1 = ds[0]
        tc = [d['纤维类别'] for d in ds[:3]]
        mc = max(set(tc), key=tc.count)

        top3_txt = ""
        for i in range(3):
            d = ds[i]
            top3_txt += f"  {i+1}. {self.fname(d['纤维名称'])}({self.cname(d['纤维类别'])}) — {d['MCA距离']:.4f}\n"
        conc_txt = self.t("conclusion_text").format(
            nm, self.fname(t1['纤维名称']), self.cname(t1['纤维类别']),
            t1['MCA距离'], top3_txt, self.cname(mc))

        # Text labels for entered observations
        input_lines = []
        for k, v in feat.items():
            input_lines.append(f"{feat_label(k, self.lang)}: {v}")
        input_text = "  |  ".join(input_lines)

        # Top-three reference image paths
        top3_imgs = []
        for i in range(3):
            d = ds[i]
            top3_imgs.append((d, self._ip(d['纤维名称'])))

        reporter = PDFReporter(lang=self.lang)

        # Prepare local and combined-result data when available.
        level2_data = None
        final_data = None
        top1_cat = ds[0]['纤维类别']
        use_lv2 = (top1_cat in LEVEL2_TRIGGER_CATS) and (self.last_level2_result is not None)
        if self.last_level2_result is not None:
            diag_labels = [
                ('石细胞', self.t('lv2_feat_stonecell')),
                ('网壁细胞', self.t('lv2_feat_meshwall')),
                ('木射线', self.t('lv2_feat_woodray')),
                ('表皮细胞', self.t('lv2_feat_epiderm')),
            ]
            level2_data = {
                'feat_diag': self.last_level2_result.get('feat_diag', {}),
                'diag_labels': diag_labels,
                'distances': self.last_level2_result.get('distances', []),
                'mca_fig_path': getattr(self, '_lv2_fig_tmp', None),
            }
        # Use the same final-result logic as the interface.
        if use_lv2:
            fd = self.last_level2_result['distances'][0]
            final_data = {'use_level2': True, 'tag_text': self.t("final_use_level2"),
                          'name': fd['纤维名称'], 'cat': fd['纤维类别']}
        else:
            fd = ds[0]
            final_data = {'use_level2': False, 'tag_text': self.t("final_use_level1"),
                          'name': fd['纤维名称'], 'cat': fd['纤维类别']}

        ok, result = reporter.generate(
            output_path=p,
            sample_name=nm,
            feat_dict=feat,
            distances=ds,
            mca_fig_path=getattr(self, '_mca_fig_tmp', None),
            top3_image_paths=top3_imgs,
            conclusion_text=conc_txt,
            confidence_level=conf_level,
            confidence_desc=self.t("conf_"+conf_level+"_desc"),
            confidence_metric=conf_metric,
            input_features_text=input_text,
            level2_data=level2_data,
            final_data=final_data,
        )
        if ok:
            messagebox.showinfo(self.t("ok"), self.t("exported_to").format(p))
        else:
            messagebox.showerror(self.t("tip"), result)

    # Tab 3: history
    def _tab3(self, tab):
        tk.Label(tab, text=self.t("history_title"), font=("微软雅黑",11,"bold"),
                 fg="#2c3e50", bg="#f0f2f5", anchor="w").pack(fill=tk.X, padx=8, pady=(8,2))

        # Action buttons
        bf = tk.Frame(tab, bg="#f0f2f5"); bf.pack(fill=tk.X, padx=8, pady=(0,4))
        ttk.Button(bf, text=self.t("btn_export_history"), command=self._export_all_history).pack(side=tk.LEFT, padx=4)
        ttk.Button(bf, text=self.t("btn_clear_history"), command=self._clear_all_history).pack(side=tk.LEFT, padx=4)

        # Scrollable record list
        self._hist_canvas = tk.Canvas(tab, bg="#fff", highlightthickness=0, bd=0)
        hs = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=self._hist_canvas.yview)
        self._hist_frame = tk.Frame(self._hist_canvas, bg="#fff")
        self._hist_win = self._hist_canvas.create_window((0,0), window=self._hist_frame, anchor="nw")
        self._hist_canvas.configure(yscrollcommand=hs.set)
        self._hist_frame.bind("<Configure>", lambda e: self._hist_canvas.configure(scrollregion=self._hist_canvas.bbox("all")))
        self._hist_canvas.bind("<Configure>", lambda e: self._hist_canvas.itemconfig(self._hist_win, width=e.width))
        self._hist_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=4)
        hs.pack(side=tk.RIGHT, fill=tk.Y, padx=(0,8), pady=4)
        ScrollHelper.bind(self._hist_canvas)
        self._refresh_history_view()

    @staticmethod
    def _history_display_result(record):
        """Read the adopted result without rewriting stored level-1/level-2 data."""
        level2 = record.get('level2') or {}
        use_level2 = bool(record.get('final_use_level2') and level2)
        if use_level2:
            return (level2.get('lv2_top1_name') or record.get('final_name', ''),
                    level2.get('lv2_top1_cat') or record.get('final_cat', ''),
                    level2.get('lv2_top1_dist', ''), True)
        return (record.get('top1_name', ''), record.get('top1_cat', ''),
                record.get('top1_dist', ''), False)

    def _refresh_history_view(self):
        if not hasattr(self, '_hist_frame'):
            return
        for w in self._hist_frame.winfo_children():
            w.destroy()
        records = self.history.all()
        self._sync_status()
        if not records:
            tk.Label(self._hist_frame, text=self.t("history_empty"),
                     font=self.FNT, fg="#aaa", bg="#fff", justify=tk.CENTER).pack(pady=60)
            return

        # Column headers
        hdr = tk.Frame(self._hist_frame, bg="#34495e"); hdr.pack(fill=tk.X, padx=4, pady=(4,0))
        headers = [
            (self.t("history_time"), 160),
            (self.t("history_name"), 120),
            (self.t("history_top1"), 160),
            (self.t("history_cat"), 120),
            (self.t("history_dist"), 80),
        ]
        for txt, w in headers:
            tk.Label(hdr, text=txt, font=("微软雅黑",9,"bold"), fg="#fff", bg="#34495e",
                     width=w//8, anchor="w").pack(side=tk.LEFT, padx=4, pady=5)
        tk.Label(hdr, text="", bg="#34495e", width=10).pack(side=tk.RIGHT, padx=4)

        for i, rec in enumerate(records):
            result_name, result_cat, result_dist, use_level2 = self._history_display_result(rec)
            bg = "#f9f9f9" if i % 2 == 0 else "#fff"
            row = tk.Frame(self._hist_frame, bg=bg, bd=0); row.pack(fill=tk.X, padx=4)
            tk.Label(row, text=rec.get('timestamp',''), font=self.FNT_S, bg=bg, fg="#555", width=20, anchor="w").pack(side=tk.LEFT, padx=4, pady=3)
            tk.Label(row, text=rec.get('sample_name',''), font=self.FNT_S, bg=bg, fg="#2c3e50", width=15, anchor="w").pack(side=tk.LEFT, padx=4, pady=3)
            tk.Label(row, text=self.fname(result_name), font=self.FNT_S, bg=bg, fg="#2980b9", width=20, anchor="w").pack(side=tk.LEFT, padx=4, pady=3)
            tk.Label(row, text=self.cname(result_cat), font=self.FNT_S, bg=bg, fg="#666", width=15, anchor="w").pack(side=tk.LEFT, padx=4, pady=3)
            tk.Label(row, text=str(result_dist), font=self.FNT_S, bg=bg, fg="#888", width=10, anchor="w").pack(side=tk.LEFT, padx=4, pady=3)

            # Delete-record button
            rid = rec.get('id')
            del_btn = tk.Label(row, text="✕", font=("Arial",10), fg="#e74c3c", bg=bg, cursor="hand2")
            del_btn.pack(side=tk.RIGHT, padx=8, pady=3)
            del_btn.bind("<Button-1>", lambda e, _id=rid: self._delete_history(_id))

            # Individual PDF export
            pdf_btn = tk.Label(row, text="📄", font=("Arial",11), fg="#2980b9", bg=bg, cursor="hand2")
            pdf_btn.pack(side=tk.RIGHT, padx=4, pady=3)
            pdf_btn.bind("<Button-1>", lambda e, _r=rec: self._export_history_pdf(_r))

            # Mark a record as Level 2 when its final result uses local comparison.
            if use_level2:
                badge = tk.Label(row, text=self.t("history_lv2_badge"),
                                 font=("微软雅黑", 8, "bold"), fg="#7d6608", bg="#f4d03f",
                                 padx=5, pady=1)
                badge.pack(side=tk.RIGHT, padx=4, pady=3)

    def _delete_history(self, record_id):
        if messagebox.askyesno(self.t("tip"), self.t("confirm_delete")):
            self.history.delete(record_id)
            self._refresh_history_view()

    def _clear_all_history(self):
        if messagebox.askyesno(self.t("tip"), self.t("confirm_clear_all")):
            self.history.clear()
            self._refresh_history_view()

    def _export_all_history(self):
        records = self.history.all()
        if not records:
            return
        p = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                         filetypes=[("Excel","*.xlsx")],
                                         initialfile="identification_history.xlsx")
        if not p:
            return
        rows = []
        for r in records:
            row = {'时间': r.get('timestamp',''),
                   '样品名称': r.get('sample_name',''),
                   '一级Top1名称': r.get('top1_name',''),
                   '一级Top1类别': r.get('top1_cat',''),
                   '一级Top1距离': r.get('top1_dist',''),
                   '置信度等级': r.get('conf_level',''),
                   '置信度数值': r.get('conf_metric','')}
            # Level-1 second and third candidates, if available
            top3 = r.get('top3', [])
            for i in range(1, 3):
                if i < len(top3):
                    d = top3[i]
                    row[f'一级Top{i+1}名称'] = d.get('name','')
                    row[f'一级Top{i+1}类别'] = d.get('cat','')
                    row[f'一级Top{i+1}距离'] = d.get('dist','')
                else:
                    row[f'一级Top{i+1}名称'] = ''
                    row[f'一级Top{i+1}类别'] = ''
                    row[f'一级Top{i+1}距离'] = ''
            # Local-result fields
            lv2 = r.get('level2')
            row['是否触发二级'] = '是' if lv2 else '否'
            # Four diagnostic input states
            diag = (lv2 or {}).get('feat_diag', {})
            for k in ['石细胞','网壁细胞','木射线','表皮细胞']:
                row[f'二级_{k}'] = diag.get(k, '')
            # Level-2 first, second and third candidates
            lv2_top3 = (lv2 or {}).get('lv2_top3', (lv2 or {}).get('top3', []))
            for i in range(3):
                if lv2 and i < len(lv2_top3):
                    d = lv2_top3[i]
                    row[f'二级Top{i+1}名称'] = d.get('name','')
                    row[f'二级Top{i+1}类别'] = d.get('cat','')
                    row[f'二级Top{i+1}距离'] = d.get('dist','')
                else:
                    row[f'二级Top{i+1}名称'] = ''
                    row[f'二级Top{i+1}类别'] = ''
                    row[f'二级Top{i+1}距离'] = ''
            # Combined conclusion
            row['最终判定纤维'] = r.get('final_name', r.get('top1_name', ''))
            row['最终判定类别'] = r.get('final_cat', r.get('top1_cat', ''))
            row['结论依据'] = '二级精细鉴定' if r.get('final_use_level2') else '一级MCA鉴定'
            # Global 16-feature vector
            if 'features' in r:
                for k, v in r['features'].items():
                    row[f'特征_{k}'] = v
            rows.append(row)
        pd.DataFrame(rows).to_excel(p, index=False)
        messagebox.showinfo(self.t("ok"), self.t("exported_to").format(p))

    # PDF export for a saved history record
    def _render_mca_fig_offline(self, sample_coords, sample_name='Unknown', level=1):
        "Render an MCA plot to a temporary PNG for saved-history PDF export."
        model = self.mca if level == 1 else self.mca_lv2
        # Chart proportions follow the paper plots.
        if level == 1:
            fig_w, fig_h = (14, 9) if self.lang == 'en' else (12.5, 9.5)
        else:
            fig_w, fig_h = (11, 9)
        fig = Figure(figsize=(fig_w, fig_h), dpi=100, facecolor='white')
        ax = fig.add_subplot(111); ax.set_facecolor('white')
        rc = model.rc
        # Precompute label offsets.
        all_x = rc[:, 0]
        all_y = rc[:, 1] if rc.shape[1] > 1 else np.zeros(rc.shape[0])
        # Spacing: global English 11, global Chinese 15, local 16.
        if level == 1:
            dist_param = 11 if self.lang == 'en' else 15
        else:
            dist_param = 16
        all_offs = auto_label_offsets(all_x, all_y, dist=dist_param)
        for cat in dict.fromkeys(model.cats):
            m = model.cats == cat
            xc = rc[m, 0]
            yc = rc[m, 1] if rc.shape[1] > 1 else np.zeros(m.sum())
            co = CP.get(cat, '#333'); mk = MM.get(cat, 'o')
            s_size = 90 if level == 1 else 110
            ax.scatter(xc, yc, c=co, marker=mk, s=s_size, edgecolors='white', linewidths=0.5,
                       label=self.cname(cat), zorder=3)
            if len(xc) >= 3:
                cv = np.cov(xc, yc); ev, evc = np.linalg.eigh(cv); o = ev.argsort()[::-1]
                ev = ev[o]; evc = evc[:, o]
                ellipse_alpha = 0.08 if level == 1 else 0.10
                ax.add_patch(Ellipse(
                    xy=(np.mean(xc), np.mean(yc)),
                    width=2*np.sqrt(max(ev[0],0)*5.991),
                    height=2*np.sqrt(max(ev[1],0)*5.991),
                    angle=np.degrees(np.arctan2(evc[1,0], evc[0,0])),
                    facecolor=co, alpha=ellipse_alpha, edgecolor=co, linewidth=1.2, linestyle='--'))
        # Font sizes: global Chinese 8.5, global English numbers 9, local 11.
        # Global English uses a numbered key; other views show names directly.
        if self.lang == 'en' and level == 1:
            order = list(dict.fromkeys(model.cats))
            idx_sorted = [i for ct in order for i in range(len(model.names)) if model.cats[i]==ct]
            num = {i:k+1 for k,i in enumerate(idx_sorted)}
            for i in range(len(model.names)):
                dx, dy, ha = all_offs[i]
                co = CP.get(model.cats[i], '#333')
                ax.annotate(str(num[i]), (all_x[i], all_y[i]),
                            xytext=(dx, dy), textcoords='offset points', fontsize=9,
                            fontweight='bold', color=co, ha=ha, va='center', zorder=4)
            lines = '\n'.join(f"{num[i]}. {FIBER_LATIN.get(model.names[i], model.names[i])}" for i in idx_sorted)
            ax.text(1.02, 0.99, lines, transform=ax.transAxes, va='top', ha='left',
                    fontsize=8.5, fontstyle='italic',
                    bbox=dict(boxstyle='round,pad=0.5', facecolor='#fafafa', edgecolor='#ccc'))
        else:
            font_size = 8.5 if (self.lang == 'zh' and level == 1) else 11
            for i in range(len(model.names)):
                dx, dy, ha = all_offs[i]
                co = CP.get(model.cats[i], '#333')
                raw_name = model.names[i]
                if self.lang == 'zh':
                    label_text = raw_name.split('（')[0].split('(')[0].strip()
                    ax.annotate(label_text, (all_x[i], all_y[i]),
                                xytext=(dx, dy), textcoords='offset points', fontsize=font_size,
                                color=co, ha=ha, va='center', zorder=4)
                else:
                    # English local labels use italicized scientific names.
                    ax.annotate(FIBER_LATIN.get(raw_name, raw_name), (all_x[i], all_y[i]),
                                xytext=(dx, dy), textcoords='offset points', fontsize=font_size,
                                fontstyle='italic', color=co, ha=ha, va='center', zorder=4)
        ax.scatter(sample_coords[0], sample_coords[1], c='red', marker='*', s=280,
                   edgecolors='darkred', linewidths=0.8, zorder=10,
                   label=f"{self.t('unknown')}: {sample_name}")
        ax.annotate(sample_name, (sample_coords[0], sample_coords[1]),
                    xytext=(7, 7), textcoords='offset points', fontsize=11, fontweight='bold',
                    color='red', zorder=11,
                    bbox=dict(boxstyle='round,pad=0.25', fc='#fff0f0', ec='#e74c3c', lw=0.8))
        vp = model.vp; vr = model.vr
        ax.set_xlabel(f'Dim1 ({vr[0]:.1f}% | Benzecri: {vp[0]:.1f}%)', fontsize=13, fontweight='bold')
        ax.set_ylabel(f'Dim2 ({vr[1]:.1f}% | Benzecri: {vp[1]:.1f}%)' if len(vr) > 1 else 'Dim2', fontsize=13, fontweight='bold')
        ax.axhline(y=0, color='#d0d0d0', linewidth=0.6, zorder=0)
        ax.axvline(x=0, color='#d0d0d0', linewidth=0.6, zorder=0)
        ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_linewidth(1.0); ax.spines['bottom'].set_color('#444')
        ax.spines['left'].set_linewidth(1.0); ax.spines['left'].set_color('#444')
        ax.tick_params(labelsize=9)
        # Global legend: upper left in two columns; local legend: lower left.
        if level == 1:
            legend_loc = 'upper left' if self.lang == 'en' else 'best'
            legend_title = 'Fiber category' if self.lang == 'en' else '纤维类别'
            leg = ax.legend(loc=legend_loc, fontsize=10, ncol=2, frameon=True, edgecolor='#ccc',
                            facecolor='#fff', framealpha=0.95, title=legend_title)
        else:
            legend_title = 'Fiber category' if self.lang == 'en' else '纤维类别'
            leg = ax.legend(loc='lower left', fontsize=11, frameon=True, edgecolor='#ccc',
                            facecolor='#fff', framealpha=0.95, title=legend_title)
        if leg.get_title():
            leg.get_title().set_fontsize(10 if level == 1 else 11)
        fig.tight_layout(pad=1.5)
        suffix = "lv1" if level == 1 else "lv2"
        fig_path = os.path.join(tempfile.gettempdir(), f"fiber_mca_{suffix}_history.png")
        fig.savefig(fig_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)
        return fig_path

    def _export_history_pdf(self, record):
        "Regenerate a PDF report from one saved history record."
        if not REPORTLAB_ENABLED:
            messagebox.showwarning(self.t("tip"), self.t("pdf_warn_missing"))
            return
        nm = record.get('sample_name', 'unknown')
        feat = record.get('features', {})
        if not feat:
            messagebox.showerror(self.t("tip"), "该历史记录缺少特征数据，无法重建 PDF")
            return
        p = filedialog.asksaveasfilename(defaultextension=".pdf",
                                         filetypes=[("PDF","*.pdf")],
                                         initialfile=f"{nm}_history_report.pdf")
        if not p:
            return

        try:
            # 1. Project the sample globally and rank all references.
            nc = self.mca.project(feat)
            rc1 = self.mca.rc
            ds = []
            for i in range(len(self.mca.names)):
                ref = rc1[i, :3]
                ds.append({
                    '纤维名称': self.mca.names[i],
                    '纤维类别': self.mca.cats[i],
                    'MCA距离': float(np.linalg.norm(nc - ref))
                })
            ds.sort(key=lambda x: x['MCA距离'])
            fig1_path = self._render_mca_fig_offline(nc, sample_name=nm, level=1)

            # 2. Recompute local results if the record used Level 2.
            level2_data = None
            if record.get('level2'):
                lv2_rec = record['level2']
                feat_diag = lv2_rec.get('feat_diag', {})
                feat_combined = {**feat, **feat_diag}
                nc2 = self.mca_lv2.project(feat_combined)
                nc2_full = np.zeros(3); nc2_full[:len(nc2)] = nc2
                rc2 = self.mca_lv2.rc
                lv2_ds = []
                for i in range(len(self.mca_lv2.names)):
                    ref2 = np.zeros(3); ref2[:min(3, rc2.shape[1])] = rc2[i, :min(3, rc2.shape[1])]
                    lv2_ds.append({
                        '纤维名称': self.mca_lv2.names[i],
                        '纤维类别': self.mca_lv2.cats[i],
                        'MCA距离': float(np.linalg.norm(nc2_full - ref2))
                    })
                lv2_ds.sort(key=lambda x: x['MCA距离'])
                fig2_path = self._render_mca_fig_offline(nc2_full, sample_name=nm, level=2)
                diag_labels = [
                    ('石细胞', self.t('lv2_feat_stonecell')),
                    ('网壁细胞', self.t('lv2_feat_meshwall')),
                    ('木射线', self.t('lv2_feat_woodray')),
                    ('表皮细胞', self.t('lv2_feat_epiderm')),
                ]
                level2_data = {
                    'feat_diag': feat_diag,
                    'diag_labels': diag_labels,
                    'distances': lv2_ds,
                    'mca_fig_path': fig2_path,
                }

            # 3. Combined conclusion
            top1_cat = ds[0]['纤维类别']
            use_lv2 = (top1_cat in LEVEL2_TRIGGER_CATS) and (level2_data is not None)
            if use_lv2:
                fd = level2_data['distances'][0]
                final_data = {'use_level2': True, 'tag_text': self.t("final_use_level2"),
                              'name': fd['纤维名称'], 'cat': fd['纤维类别']}
            else:
                fd = ds[0]
                final_data = {'use_level2': False, 'tag_text': self.t("final_use_level1"),
                              'name': fd['纤维名称'], 'cat': fd['纤维类别']}

            # 4. Global conclusion text
            t1 = ds[0]
            top3_cats = [d['纤维类别'] for d in ds[:3]]
            main_cat = max(set(top3_cats), key=top3_cats.count)
            top3_txt = "".join([f"  {i+1}. {d['纤维名称']}({d['纤维类别']}) — {d['MCA距离']:.4f}\n"
                                for i, d in enumerate(ds[:3])])
            conc_txt = self.t("conclusion_text").format(
                nm, t1['纤维名称'], t1['纤维类别'], t1['MCA距离'], top3_txt, main_cat)
            input_text = "  |  ".join([f"{k}: {v}" for k, v in feat.items()])

            # 5. Distance-gap indicator stored with the record
            conf_level = record.get('conf_level', 'medium')
            conf_metric = record.get('conf_metric', 0)

            # 6. Generate the PDF report.
            reporter = PDFReporter(lang=self.lang)
            ok, result = reporter.generate(
                output_path=p, sample_name=nm, feat_dict=feat, distances=ds,
                mca_fig_path=fig1_path, top3_image_paths=[],
                conclusion_text=conc_txt, confidence_level=conf_level,
                confidence_desc=self.t("conf_"+conf_level+"_desc"),
                confidence_metric=conf_metric, input_features_text=input_text,
                level2_data=level2_data, final_data=final_data,
            )
            if ok:
                messagebox.showinfo(self.t("ok"), self.t("exported_to").format(p))
            else:
                messagebox.showerror(self.t("tip"), str(result))
        except Exception as e:
            messagebox.showerror(self.t("tip"), f"导出失败: {e}")


# Explicitly invoked verification and reproducibility utilities
def _verification_load_module(path, name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _verification_pump(root):
    for _ in range(5):
        root.update_idletasks()
        root.update()


def _verification_walk(widget):
    yield widget
    for child in widget.winfo_children():
        yield from _verification_walk(child)


def _verification_set_reference(app, module, name, number):
    row = app.df_q.set_index('纤维名称').loc[name]
    colors = {'Brick Red', 'Dark Wine', 'Magenta'} if name == '大麻' else {'Bluish Brown', 'Blue-Violet'}
    app.cs._selected = {cid for cid, label, _hx, _group in module.FIBER_COLORS
                        if module.COLOR_NAME_EN.get(label, label) in colors}
    assert len(app.cs._selected) == len(colors)
    app.cs._refresh_trigger()
    app._cc(app.cs.get_selected())
    for key, var in {**app.ov, **app.bv}.items():
        var.set(int(row[key]))
    for key, var in (('端部_尖锐', app.es), ('端部_钝圆', app.eb), ('端部_分枝', app.ebr)):
        var.set(int(row[key]))
    assert app._feat() == {c: int(row[c]) for c in module.FEAT_COLS}
    app.nm_v.set(number)
    app._run()


def _verification_color_multiselect(app, root):
    """Exercise the real Tk color widget without creating history records."""
    from types import SimpleNamespace
    selector = app.cs
    selector.clear()
    original_wheel = root.bind_all('<MouseWheel>')
    selector._open()
    _verification_pump(root)
    dropdown = selector._dropdown_win
    canvas = selector._dropdown_canvas
    rows = dict(selector._color_rows)
    ids = list(rows)[:4]
    selector._bind_g()
    for cid, part in zip(ids, (3, 2, 1, 0)):  # swatch, name, checkbox, row
        canvas.yview_moveto(0.35)
        _verification_pump(root)
        before = canvas.yview()
        rows[cid][part].event_generate('<Button-1>', x=2, y=2)
        _verification_pump(root)
        assert cid in selector._selected
        assert selector._dropdown_win is dropdown and dropdown.winfo_exists()
        assert selector._color_rows[cid][0] is rows[cid][0], 'Do not rebuild color rows'
        np.testing.assert_allclose(canvas.yview(), before, atol=1e-6)
        assert root.bind_all('<MouseWheel>') == original_wheel
        canvas.event_generate('<MouseWheel>', delta=-120, x=5, y=5)
        _verification_pump(root)
        assert canvas.yview()[0] > before[0], 'Wheel must work after every selection'
    rows[ids[0]][3].event_generate('<Button-1>', x=2, y=2)
    _verification_pump(root)
    assert ids[0] not in selector._selected, 'Clicking a selected color must deselect it'
    selector._remove(ids[1])
    assert ids[1] not in selector._selected
    selector._clear_all()
    assert not selector._selected and dropdown.winfo_exists()
    selector._on_g(SimpleNamespace(x_root=dropdown.winfo_rootx()+dropdown.winfo_width()+30,
                                 y_root=dropdown.winfo_rooty()))
    assert not selector._dropdown_visible and not dropdown.winfo_exists()
    assert root.bind_all('<MouseWheel>') == original_wheel
    for _ in range(3):
        selector._open()
        _verification_pump(root)
        selector._close()
        _verification_pump(root)
        assert selector._gid is None and selector._bind_job is None
    assert root.bind_all('<MouseWheel>') == original_wheel


def _verification_history_results(app, root):
    """Check rendered names/categories/distances and legacy records, in memory only."""
    records = [
        {'sample_name': '2', 'top1_name': '龙须草（拟金茅）', 'top1_cat': '草类',
         'top1_dist': 0.1146, 'final_name': '稻草', 'final_cat': '草类',
         'final_use_level2': True,
         'level2': {'lv2_top1_name': '稻草', 'lv2_top1_cat': '草类', 'lv2_top1_dist': 0.0}},
        {'sample_name': '1', 'top1_name': '大麻', 'top1_cat': '韧皮麻类',
         'top1_dist': 0.0, 'final_name': '大麻', 'final_cat': '韧皮麻类', 'final_use_level2': False},
        {'sample_name': 'legacy', 'top1_name': '亚麻', 'top1_cat': '韧皮麻类', 'top1_dist': 0.2},
        {'sample_name': 'not_adopted', 'top1_name': '大麻', 'top1_cat': '韧皮麻类',
         'top1_dist': 0.3, 'final_use_level2': False,
         'level2': {'lv2_top1_name': '稻草', 'lv2_top1_cat': '草类', 'lv2_top1_dist': 0.0}},
    ]
    expected = [('稻草', '草类', 0.0, True), ('大麻', '韧皮麻类', 0.0, False),
                ('亚麻', '韧皮麻类', 0.2, False), ('大麻', '韧皮麻类', 0.3, False)]
    before = json.dumps(records, ensure_ascii=False, sort_keys=True)
    original = app.history.records
    selected_tab = app.nb.select()
    try:
        app.history.records = records
        app.nb.select(app.tab_h)
        app._refresh_history_view()
        _verification_pump(root)
        assert app.stlbl.cget('text') == app.t('history_status').format(len(records))
        rows = app._hist_frame.winfo_children()[1:]
        assert len(rows) == len(records)
        for row, rec, result in zip(rows, records, expected):
            assert app._history_display_result(rec) == result
            texts = [str(w.cget('text')) for w in row.winfo_children()]
            name, cat, distance, use_level2 = result
            assert texts[2:5] == [app.fname(name), app.cname(cat), str(distance)], texts
            assert (app.t('history_lv2_badge') in texts) == use_level2
        assert json.dumps(records, ensure_ascii=False, sort_keys=True) == before
    finally:
        app.history.records = original
        app._refresh_history_view()
        app.nb.select(selected_tab)
        _verification_pump(root)


def run_verification():
    """Verify the unchanged models and bilingual UI without writing user history."""
    import ast
    import hashlib
    import platform
    from pathlib import Path
    from types import SimpleNamespace
    HERE = Path(__file__).resolve().parent
    v8 = sys.modules[__name__]
    report = {'python': sys.version, 'platform': platform.platform(), 'tests': {}}
    oldpath = HERE.parent / '最终版-FiberQuant_V7' / 'FiberQuant_V7.py'
    if not oldpath.exists():
        oldpath = HERE / 'V7基线' / 'FiberQuant_V7.py'
    if oldpath.exists():
        v7 = _verification_load_module(oldpath, 'fiberquant_v7')
        for name in ('FIBER_FULL_DATA', 'QUANT_DATA', 'FEAT_COLS', 'LEVEL2_DIAG_DATA',
                     'LEVEL2_FEAT_COLS', 'VAR_THR', 'COLOR_OPTIONS'):
            if hasattr(v7, name):
                assert getattr(v7, name) == getattr(v8, name), name
        v7tree = ast.parse(oldpath.read_text(encoding='utf-8-sig'))
        v8tree = ast.parse((HERE / 'FiberQuant.py').read_text(encoding='utf-8-sig'))
        for name in ('MCAModel', 'HistoryManager', 'PDFReporter', 'build_quant_df',
                     'build_level2_df', 'calc_confidence', 'colors_to_binary'):
            a = next(n for n in v7tree.body if getattr(n, 'name', '') == name)
            b = next(n for n in v8tree.body if getattr(n, 'name', '') == name)
            import copy
            def without_docs(node):
                node = copy.deepcopy(node)
                for block in ast.walk(node):
                    if isinstance(block, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and ast.get_docstring(block):
                        block.body = block.body[1:]
                return ast.dump(node)
            assert without_docs(a) == without_docs(b), name
        report['tests']['V7_algorithm_and_database_unchanged'] = True
        if any((oldpath.parent / '纤维图片').glob('*.png')):
            for path in (HERE / '纤维图片').rglob('*'):
                if path.is_file():
                    original = oldpath.parent / path.relative_to(HERE)
                    assert hashlib.sha256(path.read_bytes()).digest() == hashlib.sha256(original.read_bytes()).digest()
            report['tests']['V7_image_resources_unchanged'] = True
        else:
            manifest = json.loads((HERE / 'file_checksums.json').read_text(encoding='utf-8'))
            for relative, expected in manifest.items():
                if relative.startswith('纤维图片'):
                    assert hashlib.sha256((HERE / relative).read_bytes()).hexdigest() == expected
            report['tests']['image_resources_match_saved_manifest'] = True

    for level, df, cols in ((1, v8.build_quant_df(), v8.FEAT_COLS),
                             (2, v8.build_level2_df(), v8.LEVEL2_FEAT_COLS)):
        model = v8.MCAModel(feat_cols=cols)
        model.fit(df)
        errors = [float(np.max(np.abs(model.project(row.to_dict()) - model.rc[i, :3])))
                  for i, (_, row) in enumerate(df.iterrows())]
        assert max(errors) < 1e-10
        if oldpath.exists():
            old = v7.MCAModel(feat_cols=cols)
            old.fit(df)
            np.testing.assert_array_equal(model.rc, old.rc)
            np.testing.assert_array_equal(model.vp, old.vp)
            np.testing.assert_array_equal(model.vr, old.vr)
        report['tests'][f'level{level}'] = {'reference_count': len(df),
            'max_reprojection_error': max(errors), 'raw_inertia': model.vr[:3].tolist(),
            'corrected_inertia': model.vp[:3].tolist()}

    original_history = v8.HISTORY_FILE
    original_dialogs = (messagebox.showinfo, messagebox.showerror, filedialog.asksaveasfilename)
    root = None
    try:
        with tempfile.TemporaryDirectory(prefix='fiberquant_v8_test_') as tmp:
            v8.HISTORY_FILE = str(Path(tmp) / 'history.json')
            root = tk.Tk()
            errors = []
            root.report_callback_exception = lambda kind, value, tb: errors.append(str(value))
            app = v8.FiberApp(root)
            assert root.title() == 'FiberQuant', 'Do not display the internal version in the window title'
            v8.messagebox.showinfo = lambda *a, **kw: None
            v8.messagebox.showerror = lambda *a, **kw: errors.append(str(a))
            for lang in ('en', 'zh'):
                if app.lang != lang:
                    app._toggle_lang()
                root.geometry('1280x880')
                app.nb.select(app.tab_i)
                _verification_pump(root)
                _verification_color_multiselect(app, root)
                report['tests'][f'color_multiselect_{lang}'] = 'passed: four click targets/continuous selection/deselection/scroll position/wheel/global binding preserved/clear/outside close/reopen'
                _verification_history_results(app, root)
                report['tests'][f'history_final_result_{lang}'] = 'passed: rendered final name/category/distance/level2 badge/level1 fallback/legacy compatibility/no record mutation'
                for name, number in (('大麻', '1'), ('稻草', '2')):
                    _verification_set_reference(app, v8, name, number)
                    _verification_pump(root)
                    first = app.last_result['distances'][0]
                    assert app.stlbl.cget('text') == app.t('id_done').format(
                        number, app.fname(first['纤维名称']), app.cname(first['纤维类别']))
                    detail_sections = {str(widget.cget('text')) for widget in _verification_walk(app.rfr)
                                       if widget.winfo_class() == 'TLabelframe'}
                    for key in ('res_feat_vec', 'res_dist', 'res_top3', 'res_conclusion', 'res_confidence'):
                        assert app.t(key) in detail_sections, f'Missing detail section: {key}'
                    if name == '稻草':
                        diag = dict(zip(v8.LEVEL2_DIAG_COLS, (0, 0, 0, 1)))
                        for key, var in app.lv2_vars.items():
                            var.set(diag[key])
                        app._run_level2()
                        _verification_pump(root)
                        assert app.last_level2_result['distances'][0]['纤维名称'] == name
                        assert app.stlbl.cget('text') == app.t('id_done').format(
                            number, app.fname(name), app.cname('草类'))
                        app._clear_level2()
                        assert app.stlbl.cget('text') == app.t('id_done').format(
                            number, app.fname(first['纤维名称']), app.cname(first['纤维类别']))
                        for key, var in app.lv2_vars.items():
                            var.set(diag[key])
                        app._run_level2()
                        _verification_pump(root)
                    else:
                        assert app.last_result['distances'][0]['纤维名称'] == name
                    expected_status = app.stlbl.cget('text')
                    app.nb.select(app.tab_h)
                    _verification_pump(root)
                    assert app.stlbl.cget('text') == app.t('history_status').format(0)
                    app.history.records = [{}, {}]
                    app._sync_status()
                    assert app.stlbl.cget('text') == app.t('history_status').format(2)
                    app.history.records = []
                    app._refresh_history_view()
                    assert app.stlbl.cget('text') == app.t('history_status').format(0)
                    app.nb.select(app.tab_q)
                    _verification_pump(root)
                    assert app.stlbl.cget('text') == app.t('ready').format(len(v8.FIBER_FULL_DATA))
                    app.nb.select(app.tab_i)
                    _verification_pump(root)
                    assert app.stlbl.cget('text') == expected_status
                    report['tests'][f'status_{lang}_{number}'] = 'passed: final result/history count/query/page switching/level2 clear'
                    # Default overview must show the entire chart at supported window sizes.
                    for geometry in ('1100x750', '1280x880', '1480x850'):
                        root.geometry(geometry)
                        _verification_pump(root)
                        app.chart_canvas.redraw()
                        canvas = app.chart_canvas
                        iw, ih = canvas.display_size
                        cw, ch = canvas.winfo_width(), canvas.winfo_height()
                        assert iw > 100 and ih > 100
                        x, y = canvas.coords(canvas.image_id)
                        assert 0 <= x and 0 <= y and x + iw <= cw and y + ih <= ch, geometry
                        ow, oh = canvas.original.size
                        assert abs(iw / ih - ow / oh) < 0.02, 'The chart must not be stretched'
                        assert app.result_nb.select() == str(app.overview)
                        assert app.chart_level.get() == (2 if name == '稻草' else 1)
                        for widget in _verification_walk(app.ff):
                            if widget.winfo_class() in ('TRadiobutton', 'TEntry'):
                                x = widget.winfo_rootx() - app.ff.winfo_rootx()
                                assert x >= 0 and x + widget.winfo_width() <= app.ff.winfo_width(), (geometry, widget)
                        assert abs(app.form_canvas.xview()[1] - app.form_canvas.xview()[0] - 1) < 1e-6
                        # The magnifier samples the high-resolution chart, not screen pixels.
                        canvas.magnifier_enabled.set(True)
                        canvas.toggle_magnifier()
                        for dx, dy in ((iw / 2, ih / 2), (iw - 2, 2), (2, ih - 2)):
                            x0, y0 = canvas.coords(canvas.image_id)
                            event = SimpleNamespace(x=x0 + dx, y=y0 + dy, delta=120)
                            canvas.event_generate('<Motion>', x=round(event.x), y=round(event.y))
                            _verification_pump(root)
                            assert canvas.itemcget(canvas.lens_image, 'state') == 'normal'
                            lx, ly, lw, lh = canvas.lens_bounds
                            assert lx >= 0 and ly >= 0 and lx + lw <= cw and ly + lh <= ch
                        canvas.adjust_magnifier(SimpleNamespace(x=x0+iw/2, y=y0+ih/2, delta=120))
                        assert 2 <= canvas.magnification <= 5
                        # Letterbox margins, redraws and short boundary excursions must not hide it.
                        canvas.show_lens(SimpleNamespace(x=0, y=ch/2))
                        assert canvas.itemcget(canvas.lens_image, 'state') == 'normal'
                        canvas.redraw()
                        assert canvas.itemcget(canvas.lens_image, 'state') == 'normal'
                        canvas._leave_chart()
                        assert canvas.itemcget(canvas.lens_image, 'state') == 'normal'
                        canvas._enter_chart()
                        assert canvas.hide_job is None
                        canvas._leave_chart()
                        elapsed = tk.BooleanVar(root, False)
                        root.after(230, lambda: elapsed.set(True))
                        root.wait_variable(elapsed)
                        assert canvas.itemcget(canvas.lens_image, 'state') == 'hidden'
                        canvas.show_lens(SimpleNamespace(x=cw/2-2, y=ch/2))
                        side = canvas.lens_side.copy()
                        canvas.show_lens(SimpleNamespace(x=cw/2+2, y=ch/2))
                        if cw > 750:
                            assert canvas.lens_side == side, 'Do not flip at the canvas midpoint'
                        assert canvas.cget('cursor') == 'arrow'
                        assert isinstance(app.magnifier_button, v8.MagnifierControl)
                        assert app.magnifier_button.winfo_x() >= 12
                        assert app.magnifier_button.winfo_x() + 78 <= app.chart_tools.winfo_width()-12
                        if lang == 'en' and name == '大麻':
                            assert canvas.list_anchor is not None
                            expected = canvas.coords(canvas.image_id)[0] + iw*canvas.list_anchor
                            actual = app.magnifier_button.winfo_x() + 39
                            assert abs(expected-actual) < 2, 'Place the switch over the actual Latin-name list'
                        canvas.hide_lens()
                        assert canvas.lens_bounds is None
                        canvas.magnifier_enabled.set(False)
                        canvas.toggle_magnifier()
                        assert canvas.itemcget(canvas.lens_image, 'state') == 'hidden'
                        assert app.magnifier_button.instate(['!disabled'])
                        for widget in _verification_walk(app.ff):
                            if widget.winfo_class() == 'TRadiobutton' and widget.grid_info().get('column') == 3:
                                right = widget.winfo_rootx() - app.ff.winfo_rootx() + widget.winfo_width()
                                assert app.ff.winfo_width() - right >= 16, 'Keep space before the scrollbar'
                    assert not getattr(app, 'lv2_panel_expanded', False) or name != '稻草'
                    fig = app.charts[app.chart_level.get()]
                    viewer = v8.FullChartViewer(root, fig, lang, 2 if name == '稻草' else 1)
                    assert 'V8' not in viewer.title()
                    _verification_pump(root)
                    assert viewer.zoom <= 1.0
                    viewer.actual()
                    viewer.change_zoom(1.25)
                    _verification_pump(root)
                    assert viewer.zoom == 1.25
                    viewer.fit()
                    _verification_pump(root)
                    viewer.close()
                    # PDF export is exercised with real results, only the save dialog is redirected.
                    pdf = Path(tmp) / f'{lang}_{number}.pdf'
                    v8.filedialog.asksaveasfilename = lambda **kw: str(pdf)
                    app._exp_pdf()
                    assert pdf.exists() and pdf.stat().st_size > 10000
                    excel = Path(tmp) / f'{lang}_{number}.xlsx'
                    v8.filedialog.asksaveasfilename = lambda **kw: str(excel)
                    app._exp()
                    assert excel.exists() and excel.stat().st_size > 1000
                    app.result_nb.select(1)
                    _verification_pump(root)
                    app._show_chart()
                    _verification_pump(root)
                    report['tests'][f'UI_{lang}_{number}'] = 'passed: overview at 3 sizes/form right gutter/rounded magnifier/edge stability/delayed hide/slider and species-list alignment/wheel/level switch/details/optional zoom/PDF/Excel'
            assert not errors, errors
            assert not Path(v8.HISTORY_FILE).exists(), 'Regression tests must not save user history'
    finally:
        v8.HISTORY_FILE = original_history
        messagebox.showinfo, messagebox.showerror, filedialog.asksaveasfilename = original_dialogs
        if root is not None:
            try:
                root.destroy()
            except tk.TclError:
                pass
    report['source_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    executable = HERE / 'FiberQuant.exe'
    if executable.exists():
        report['executable_sha256'] = hashlib.sha256(executable.read_bytes()).hexdigest()
    (HERE / 'verification_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return report

def export_reproducibility():
    """Export matrices, data, dependencies and checksums; never build or modify the EXE."""
    import difflib
    import hashlib
    import importlib.metadata as metadata
    import platform
    from pathlib import Path
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name
    HERE = Path(__file__).resolve().parent
    app = sys.modules[__name__]
    out = HERE / 'reproducibility_data'
    out.mkdir(exist_ok=True)
    with app.pd.ExcelWriter(out / 'reference_matrices.xlsx') as writer:
        app.build_quant_df().to_excel(writer, sheet_name='Global_33x16', index=False)
        app.build_level2_df().to_excel(writer, sheet_name='Local_9x20', index=False)
    (out / 'source_descriptions_zh.json').write_text(json.dumps(app.FIBER_FULL_DATA, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'diagnostic_features_zh.json').write_text(json.dumps({'columns': app.LEVEL2_DIAG_COLS, 'data': app.LEVEL2_DIAG_DATA}, ensure_ascii=False, indent=2), encoding='utf-8')
    roots = ['numpy', 'pandas', 'matplotlib', 'Pillow', 'reportlab', 'openpyxl', 'pyinstaller']
    todo = list(roots)
    versions = {}
    while todo:
        name = canonicalize_name(todo.pop())
        if name in versions:
            continue
        dist = metadata.distribution(name)
        versions[name] = dist.version
        for raw in dist.requires or []:
            req = Requirement(raw)
            if req.marker is None or req.marker.evaluate({'extra': ''}):
                todo.append(req.name)
    (HERE / 'requirements-lock.txt').write_text('\n'.join(f'{k}=={v}' for k, v in sorted(versions.items())) + '\n', encoding='utf-8')
    (HERE / 'build_environment.json').write_text(json.dumps({'python': sys.version, 'platform': platform.platform(), 'tk': app.tk.TkVersion, 'dependencies': versions}, ensure_ascii=False, indent=2), encoding='utf-8')
    baseline = HERE / 'V7基线' / 'FiberQuant_V7.py'
    if baseline.exists():
        diff = difflib.unified_diff(baseline.read_text(encoding='utf-8-sig').splitlines(True),
                                    (HERE / 'FiberQuant.py').read_text(encoding='utf-8-sig').splitlines(True),
                                    fromfile='FiberQuant_V7.py', tofile='FiberQuant.py')
        (HERE / 'source_changes.patch').write_text(''.join(diff), encoding='utf-8')
    files = [HERE / 'FiberQuant.py', HERE / 'FiberQuant.spec', baseline]
    files += sorted(Path(IMAGE_FOLDER).rglob('*'))
    exe = HERE / 'FiberQuant.exe'
    if exe.exists():
        files.append(exe)
    manifest = {str(path.relative_to(HERE)): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in files if path.is_file()}
    (HERE / 'file_checksums.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Exported reference data, locked requirements, build environment, source diff and SHA256 manifest.')
    


def _verification_demo(chinese=False, level2=False, magnifier=False):
    """Interactive reference demonstration using temporary, disposable history."""
    from pathlib import Path
    module = sys.modules[__name__]
    original_history = module.HISTORY_FILE
    root = None
    with tempfile.TemporaryDirectory(prefix='fiberquant_demo_') as tmp:
        try:
            module.HISTORY_FILE = str(Path(tmp) / 'history.json')
            root = tk.Tk()
            app = FiberApp(root)
            if app.lang != ('zh' if chinese else 'en'):
                app._toggle_lang()
            app.nb.select(app.tab_i)
            root.update()
            _verification_set_reference(app, module, '稻草' if level2 else '大麻', '2' if level2 else '1')
            if level2:
                for key, var in app.lv2_vars.items():
                    var.set(int(key == '表皮细胞'))
                app._run_level2()
            if magnifier:
                def show_demo_lens():
                    canvas = app.chart_canvas
                    canvas.magnifier_enabled.set(True)
                    canvas.toggle_magnifier()
                    x0, y0 = canvas.coords(canvas.image_id)
                    iw, ih = canvas.display_size
                    canvas.event_generate('<Motion>', x=round(x0+iw*.94), y=round(y0+ih*.20))
                root.after(1500, show_demo_lens)
            root.mainloop()
        finally:
            module.HISTORY_FILE = original_history
            if root is not None:
                try:
                    root.destroy()
                except tk.TclError:
                    pass


def main(argv=None):
    """No arguments: original GUI. Explicit flags: reproducibility utilities."""
    import argparse
    parser = argparse.ArgumentParser(
        description='FiberQuant: desktop application and single-file reproducibility tools.',
        epilog='No options opens the unchanged GUI. Keep the image resources beside this file.')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--verify', action='store_true', help='Run numerical and bilingual Tk UI regression tests.')
    modes.add_argument('--export-reproducibility', action='store_true', help='Export reference data, environment and checksums; leave EXE unchanged.')
    modes.add_argument('--interactive', '--demo', action='store_true', help='Open a reference demonstration with temporary history.')
    parser.add_argument('--chinese', action='store_true', help='Use Chinese in the interactive demonstration.')
    parser.add_argument('--level2', action='store_true', help='Show reference sample 2 (rice straw) in the demonstration.')
    parser.add_argument('--magnifier', action='store_true', help='Enable the magnifier in the demonstration.')
    args = parser.parse_args(argv)
    if (args.chinese or args.level2 or args.magnifier) and not args.interactive:
        parser.error('--chinese, --level2 and --magnifier require --interactive or --demo.')
    if args.verify:
        return run_verification()
    if args.export_reproducibility:
        return export_reproducibility()
    if args.interactive:
        return _verification_demo(args.chinese, args.level2, args.magnifier)
    root = tk.Tk()
    app = FiberApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
