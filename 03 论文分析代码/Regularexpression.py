"""
纤维特征定量转换脚本 (修正版)
==================================
核心修正：每列描述独立处理，杜绝跨列干扰
量化规则：
  - 二值化(0/1)：存在与否（球状膨大、草酸钙、端部形态等）
  - 序数编码(0/1/2)：程度递进（0=无/极弱, 1=中等/隐约, 2=强/明显）
"""

import numpy as np
import pandas as pd
import re

# === 1. 环境兼容性 ===
if not hasattr(np, 'int_'): np.int_ = np.int64
if not hasattr(np, 'float_'): np.float_ = np.float64
if not hasattr(np, 'bool_'): np.bool_ = np.bool_

# === 2. 文件路径（请根据实际情况修改） ===
file_path = r"C:\Users\llf91\Desktop\正则表达式\纤维信息.xlsx"

print("⏳ 正在读取定性文本数据...")
df_raw = pd.read_excel(file_path, header=None, dtype=str)

# === 3. 智能定位表头 ===
header_idx = -1
for i in range(min(15, len(df_raw))):
    if "纤维名称" in "".join(df_raw.iloc[i].dropna().astype(str)):
        header_idx = i
        break

if header_idx == -1:
    print("❌ 未找到含有'纤维名称'的表头行")
    exit()

print(f"✅ 表头行定位于第 {header_idx} 行")


# === 4. 工具函数 ===
def is_empty(val):
    """判断单元格是否为空/未提及"""
    t = str(val).strip()
    return t in ['', 'nan', '/', 'None', 'NaN', 'nan\n']


def get_text(row, col_idx):
    """安全获取指定列的文本，空值返回空字符串"""
    try:
        val = row.iloc[col_idx]
        return '' if is_empty(val) else str(val).strip()
    except (IndexError, KeyError):
        return ''


def clean_negation(text):
    """移除否定短语，便于后续正面匹配"""
    cleaned = re.sub(r'没有.*?明显', '【无】', text)    # "没有明显的纹理"→消除"明显"
    cleaned = re.sub(r'不太明显', '【弱】', cleaned)
    cleaned = re.sub(r'不明显', '【无】', cleaned)
    cleaned = re.sub(r'不可见|看不清|常不可见|几乎不可见', '【无】', cleaned)
    cleaned = re.sub(r'不太容易观察|不太容易发现|不易发现|不易观察|常不易发现', '【弱】', cleaned)
    cleaned = re.sub(r'不太清晰|不太均匀', '【弱】', cleaned)
    return cleaned


# === 5. 逐行提取 17 维特征 ===
print("\n🚀 开始逐列独立提取 17 维特征...")
quantified_data = []
current_category = ''

data = df_raw.iloc[header_idx + 1:]
skip_names = {'', 'nan', '纤维名称', '韧皮麻类', '桑檀皮类', '瑞香皮类', '藤皮类',
              '竹类', '草类', '木浆', '叶麻类和籽毛类', '木材类', '禾草类'}

for idx, row in data.iterrows():
    name = str(row.iloc[1]).strip()

    # 更新纤维类别（仅在有值时更新）
    cat = str(row.iloc[0]).strip()
    if cat not in ['', 'nan']:
        current_category = cat

    # 跳过无效行
    if name in skip_names or '平均' in name:
        continue

    # ---------- 逐列读取原始文本 ----------
    color   = get_text(row, 11)   # 纤维颜色
    morph   = get_text(row, 12)   # 纤维形态
    surface = get_text(row, 13)   # 纤维表面纹理
    cavity  = get_text(row, 14)   # 细胞腔
    endpart = get_text(row, 15)   # 纤维端部形态
    pectin  = get_text(row, 16)   # 胶质膜
    pit     = get_text(row, 17)   # 纹孔形态
    fibril  = get_text(row, 18)   # 分丝帚化现象
    ball    = get_text(row, 19)   # 球状膨大现象
    cell    = get_text(row, 20)   # 杂细胞
    crystal = get_text(row, 21)   # 非细胞类杂质

    # ================================================================
    # A. 颜色系 (二值化：含对应色系关键词→1，否则→0)
    # ================================================================
    color_red_purple  = 1 if re.search(r'红|紫', color) else 0
    color_yellow_brown = 1 if re.search(r'棕|黄', color) else 0
    color_blue_purple = 1 if re.search(r'蓝|紫', color) else 0

    # ================================================================
    # B. 形态_粗细不均度 (序数 0/1/2)
    #    仅读取「形态」列，不受其他列干扰
    #    2: 粗细差距大、整体不均、中段明显加宽鼓起
    #    1: 略有不同、有加宽但幅度不大、扭曲/螺旋
    #    0: 均匀、匀整、或未提及
    # ================================================================
    if not morph:
        v_uneven = 0
    else:
        m_clean = clean_negation(morph)
        if re.search(r'粗细差距较大|整体粗细不均|明显.*鼓起|加宽.*明显|非常明显.*加宽', m_clean):
            v_uneven = 2
        elif re.search(r'略有不同|加宽|扭曲|螺旋|弯曲度不大|不规则|不太均匀', m_clean):
            v_uneven = 1
        elif re.search(r'均匀|匀整|平滑|柱状|直挺', m_clean):
            v_uneven = 0
        else:
            v_uneven = 0

    # ================================================================
    # C. 表面_横节明显度 (序数 0/1/2)
    #    仅读取「表面纹理」列
    #    2: 明显/清晰/密集/凸起/加粗/竹节
    #    1: 有横节但浅细/稀疏/不太明显/细小
    #    0: 无纹理/未提及
    # ================================================================
    if not surface:
        v_surface = 0
    else:
        s_clean = clean_negation(surface)
        has_positive = bool(re.search(r'明显|清晰|密集|凸起|加粗|竹节', s_clean))
        has_any_node = bool(re.search(r'横节|节纹|横纹|细横', surface))
        has_no_texture = bool(re.search(r'^没有.*纹理', surface))  # 仅匹配开头即为"没有"
        # 优先级：有明确正面描述(2) > 有横节但弱(1) > 无纹理(0)
        if has_positive:
            v_surface = 2
        elif has_any_node:
            v_surface = 1
        elif has_no_texture:
            v_surface = 0
        else:
            v_surface = 0

    # ================================================================
    # D. 细胞腔_明显度 (序数 0/1/2)
    #    仅读取「细胞腔」列
    #    关键：先判断否定/弱描述，再判断正面描述
    #    2: 明显/宽大/非常明显
    #    1: 可见/隐约/窄细(可见)/不太明显/清晰/稍宽
    #    0: 不明显/不可见/看不清/未提及
    # ================================================================
    if not cavity:
        v_cavity = 0
    else:
        has_bu_mingxian = bool(re.search(r'不明显', cavity))
        has_butai_mingxian = bool(re.search(r'不太明显', cavity))
        has_invisible = bool(re.search(r'不可见|看不清|常不可见|几乎不可见', cavity))
        has_faint = bool(re.search(r'隐约|稍宽|稍', cavity))
        has_obvious = bool(re.search(r'明显|宽大|宽而明', clean_negation(cavity)))
        has_visible = bool(re.search(r'可见|清晰|细线|带状|窄细|窄小|大小不一|稍宽|均匀连续', clean_negation(cavity)))

        if has_bu_mingxian and not has_butai_mingxian:
            # "不明显" → 基本看不见，但如果同时有"隐约"则给1
            v_cavity = 1 if has_faint else 0
        elif has_invisible:
            v_cavity = 1 if has_faint else 0
        elif has_butai_mingxian:
            v_cavity = 1
        elif has_obvious:
            v_cavity = 2
        elif has_visible:
            v_cavity = 1
        else:
            v_cavity = 0

    # ================================================================
    # E. 端部形态 (三个二值化特征，仅读取「端部」列)
    # ================================================================
    # 端部_尖锐：尖/尖细/尖削/渐尖/尖锥
    v_end_sharp = 1 if re.search(r'尖', endpart) else 0

    # 端部_钝圆：钝/断头/切断/平截/圆头/平头
    if endpart:
        v_end_blunt = 1 if (re.search(r'钝|断头|切断|平截|圆头|平头', endpart)
                            and not re.search(r'无断头', endpart)) else 0
    else:
        v_end_blunt = 0

    # 端部_分枝：分枝/散开/帚状/鹿角/疙瘩串
    v_end_branch = 1 if re.search(r'分枝|散开|帚状|鹿角', endpart) else 0

    # ================================================================
    # F. 纹孔_明显度 (序数 0/1/2)
    #    仅读取「纹孔」列
    #    2: 布满/密集/明显/大纹孔
    #    1: 有纹孔/可见/细孔
    #    0: 未提及
    # ================================================================
    if not pit:
        v_pit = 0
    else:
        p_clean = clean_negation(pit)
        if re.search(r'布满|密集|明显|大纹孔|大.*纹孔', p_clean):
            v_pit = 2
        elif re.search(r'纹孔|孔纹|细孔|斜孔', pit):
            v_pit = 1
        else:
            v_pit = 0

    # ================================================================
    # G. 分丝帚化_程度 (序数 0/1/2)
    #    仅读取「帚化」列
    #    2: 明显/严重/大部分
    #    1: 有/轻微/一定程度/偶见/起毛/细微
    #    0: 无/未提及/"不太容易观察"
    # ================================================================
    if not fibril:
        v_fibril = 0
    else:
        f_clean = clean_negation(fibril)
        if re.search(r'不太容易|不易', fibril):
            v_fibril = 0
        elif re.search(r'明显|严重|大部分', f_clean):
            v_fibril = 2
        elif re.search(r'有|轻微|一定程度|起毛|分丝|帚|溃散|细微', f_clean):
            v_fibril = 1
        else:
            v_fibril = 0

    # ================================================================
    # H. 球状膨大_有无 (二值化 0/1)
    #    仅读取「球状膨大」列
    # ================================================================
    if not ball:
        v_ball = 0
    else:
        v_ball = 1 if re.search(r'有|会|出现|偶|串珠', ball) else 0

    # ================================================================
    # I. 特征细胞_草酸钙 (二值化 0/1)
    #    读取「非细胞类杂质」列，排除"暂未发现""未见"等否定
    # ================================================================
    if not crystal:
        v_crystal = 0
    elif re.search(r'暂未发现|未见|无草酸钙|未发现', crystal):
        v_crystal = 0
    elif re.search(r'草酸钙|晶簇|簇晶|方晶|单晶|晶体|菱形', crystal):
        v_crystal = 1
    else:
        v_crystal = 0

    # ================================================================
    # J. 特征细胞_导管 (二值化 0/1)
    #    读取「杂细胞」列
    # ================================================================
    if not cell:
        v_vessel = 0
    elif re.search(r'无导管|未见导管', cell):
        v_vessel = 0
    elif re.search(r'导管', cell):
        v_vessel = 1
    else:
        v_vessel = 0

    # ================================================================
    # K. 特征细胞_筛管 (二值化 0/1)
    #    读取「杂细胞」列
    # ================================================================
    if not cell:
        v_sieve = 0
    elif re.search(r'无筛管', cell):
        v_sieve = 0
    elif re.search(r'筛管|伴胞', cell):
        v_sieve = 1
    else:
        v_sieve = 0

    # ================================================================
    # L. 胶质膜_明显度 (序数 0/1/2)
    #    仅读取「胶质膜」列
    #    2: 明显/套筒/厚
    #    1: 有/可见/薄/偶见/零星/不连续
    #    0: 未提及
    # ================================================================
    if not pectin:
        v_pectin = 0
    else:
        pe_clean = clean_negation(pectin)
        if re.search(r'明显|套筒|厚', pe_clean):
            v_pectin = 2
        elif re.search(r'有|可见|薄|偶见|零星|褶皱|脱落|延长|胶质膜', pectin):
            v_pectin = 1
        else:
            v_pectin = 0

    # === 打包 ===
    quantified_data.append({
        '纤维类别': current_category,
        '纤维名称': name,
        '颜色_红紫系': color_red_purple,
        '颜色_黄棕系': color_yellow_brown,
        '颜色_蓝紫系': color_blue_purple,
        '形态_粗细不均度': v_uneven,
        '表面_横节明显度': v_surface,
        '细胞腔_明显度': v_cavity,
        '端部_尖锐': v_end_sharp,
        '端部_钝圆': v_end_blunt,
        '端部_分枝': v_end_branch,
        '纹孔_明显度': v_pit,
        '分丝帚化_程度': v_fibril,
        '球状膨大_有无': v_ball,
        '非细胞类杂质_草酸钙': v_crystal,
        '特征细胞_导管': v_vessel,
        '特征细胞_筛管': v_sieve,
        '胶质膜_明显度': v_pectin,
    })

# === 6. 输出结果 ===
df_result = pd.DataFrame(quantified_data)
print(f"\n🎉 提取完成！共 {len(df_result)} 条纤维，18 列（含类别+名称+16特征）")
print("\n预览：")
print(df_result.to_string(index=False))

output_path = r"C:\Users\llf91\Desktop\定量转换结果.xlsx"
df_result.to_excel(output_path, index=False)
print(f"\n✅ 已保存至：{output_path}")
