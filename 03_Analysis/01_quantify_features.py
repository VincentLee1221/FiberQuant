"Encode 16 fiber features from separate Chinese source-description columns. Binary and ordinal coding and negative-expression rules are preserved."

import numpy as np
import pandas as pd
import re
from pathlib import Path

# 1. Dependency compatibility
if not hasattr(np, 'int_'): np.int_ = np.int64
if not hasattr(np, 'float_'): np.float_ = np.float64
if not hasattr(np, 'bool_'): np.bool_ = np.bool_

# 2. Input path
file_path = str(Path(__file__).resolve().parent / "data" / "source_descriptions_zh.xlsx")

print("Reading source descriptions...")
df_raw = pd.read_excel(file_path, header=None, dtype=str)

# 3. Locate the source-table header
header_idx = -1
for i in range(min(15, len(df_raw))):
    if "纤维名称" in "".join(df_raw.iloc[i].dropna().astype(str)):
        header_idx = i
        break

if header_idx == -1:
    print("Source fiber-name header not found.")
    exit()

print(f"Header found at row {header_idx}")


# 4. Text-processing helpers
def is_empty(val):
    "Check whether the source cell is empty or unreported."
    t = str(val).strip()
    return t in ['', 'nan', '/', 'None', 'NaN', 'nan\n']


def get_text(row, col_idx):
    "Read one descriptive cell safely; return an empty string for missing values."
    try:
        val = row.iloc[col_idx]
        return '' if is_empty(val) else str(val).strip()
    except (IndexError, KeyError):
        return ''


def clean_negation(text):
    "Mask negative phrases before checking positive descriptive terms."
    cleaned = re.sub(r'没有.*?明显', '【无】', text)    # Remove negated positive terms before positive matching.
    cleaned = re.sub(r'不太明显', '【弱】', cleaned)
    cleaned = re.sub(r'不明显', '【无】', cleaned)
    cleaned = re.sub(r'不可见|看不清|常不可见|几乎不可见', '【无】', cleaned)
    cleaned = re.sub(r'不太容易观察|不太容易发现|不易发现|不易观察|常不易发现', '【弱】', cleaned)
    cleaned = re.sub(r'不太清晰|不太均匀', '【弱】', cleaned)
    return cleaned


# 5. Extract 16 feature codes independently by source column.
print("\nExtracting 16 feature codes from separate source columns...")
quantified_data = []
current_category = ''

data = df_raw.iloc[header_idx + 1:]
skip_names = {'', 'nan', '纤维名称', '韧皮麻类', '桑檀皮类', '瑞香皮类', '藤皮类',
              '竹类', '草类', '木浆', '叶麻类和籽毛类', '木材类', '禾草类'}

for idx, row in data.iterrows():
    name = str(row.iloc[1]).strip()

    # Update the current class only when a class value is present.
    cat = str(row.iloc[0]).strip()
    if cat not in ['', 'nan']:
        current_category = cat

    # Skip headings, empty records and aggregate rows.
    if name in skip_names or '平均' in name:
        continue

    # Read the original descriptive fields separately.
    color   = get_text(row, 11)   # Color
    morph   = get_text(row, 12)   # Fiber morphology
    surface = get_text(row, 13)   # Surface markings
    cavity  = get_text(row, 14)   # Lumen
    endpart = get_text(row, 15)   # End shape
    pectin  = get_text(row, 16)   # Translucent membrane
    pit     = get_text(row, 17)   # Pit morphology
    fibril  = get_text(row, 18)   # Fibrillation
    ball    = get_text(row, 19)   # Bulbous swelling
    cell    = get_text(row, 20)   # Associated cells
    crystal = get_text(row, 21)   # Non-cellular inclusions

    # ================================================================
    # A. Color groups: keyword present = 1, otherwise 0.
    # ================================================================
    color_red_purple  = 1 if re.search(r'红|紫', color) else 0
    color_yellow_brown = 1 if re.search(r'棕|黄', color) else 0
    color_blue_purple = 1 if re.search(r'蓝|紫', color) else 0

    # ================================================================
    # B. Width variation, ordinal 0/1/2
    # Use the morphology column only.
    # 2: pronounced unevenness or distinctly wider middle.
    # 1: slight variation, moderate widening, twisting or a spiral form.
    # 0: uniform width or no statement.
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
    # C. Cross-marking prominence, ordinal 0/1/2
    # Use the surface-description column only.
    # 2: distinct, dense, raised, thickened or bamboo-like nodes.
    # 1: shallow, fine, sparse or weakly visible nodes.
    # 0: absent or not mentioned.
    # ================================================================
    if not surface:
        v_surface = 0
    else:
        s_clean = clean_negation(surface)
        has_positive = bool(re.search(r'明显|清晰|密集|凸起|加粗|竹节', s_clean))
        has_any_node = bool(re.search(r'横节|节纹|横纹|细横', surface))
        has_no_texture = bool(re.search(r'^没有.*纹理', surface))  # Check explicit absence at the start of the description.
        # Prioritize distinct presence, then weak presence, then absence.
        if has_positive:
            v_surface = 2
        elif has_any_node:
            v_surface = 1
        elif has_no_texture:
            v_surface = 0
        else:
            v_surface = 0

    # ================================================================
    # D. Lumen prominence, ordinal 0/1/2
    # Use the lumen-description column only.
    # Check negative or weak descriptions before positive terms.
    # 2: distinct, broad or very distinct.
    # 1: visible, faint, narrow but visible, clear or slightly wide.
    # 0: indistinct, invisible or not mentioned.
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
            # An otherwise indistinct lumen with faint visibility receives 1.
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
    # E. Three binary end-shape features from the end-description column.
    # ================================================================
    # Pointed, tapered or conical ends.
    v_end_sharp = 1 if re.search(r'尖', endpart) else 0

    # Blunt, cut-off, truncated or rounded ends.
    if endpart:
        v_end_blunt = 1 if (re.search(r'钝|断头|切断|平截|圆头|平头', endpart)
                            and not re.search(r'无断头', endpart)) else 0
    else:
        v_end_blunt = 0

    # Branched, spreading, broom-like or antler-like ends.
    v_end_branch = 1 if re.search(r'分枝|散开|帚状|鹿角', endpart) else 0

    # ================================================================
    # F. Pit prominence, ordinal 0/1/2
    # Use the pit-description column only.
    # 2: abundant, dense, distinct or large pits.
    # 1: pits present, visible or fine.
    # 0: not mentioned.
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
    # G. Fibrillation, ordinal 0/1/2
    # Use the fibrillation-description column only.
    # 2: distinct, severe or affecting most of the material.
    # 1: present, slight, occasional or finely fibrillated.
    # 0: absent, not mentioned or difficult to observe.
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
    # H. Bulbous swelling, binary 0/1
    # Use the swelling-description column only.
    # ================================================================
    if not ball:
        v_ball = 0
    else:
        v_ball = 1 if re.search(r'有|会|出现|偶|串珠', ball) else 0

    # ================================================================
    # I. Calcium oxalate, binary 0/1
    # Use the non-cellular-inclusion column and exclude explicit absence.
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
    # J. Vessels, binary 0/1
    # Use the associated-cell description.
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
    # K. Sieve tubes, binary 0/1
    # Use the associated-cell description.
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
    # L. Translucent-membrane prominence, ordinal 0/1/2
    # Use the membrane-description column only.
    # 2: distinct, sleeve-like or thick.
    # 1: present, visible, thin, occasional, sparse or discontinuous.
    # 0: not mentioned.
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

    # Assemble one output record.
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

# 6. Export the coded matrix
df_result = pd.DataFrame(quantified_data)
print(f"\nEncoded {len(df_result)} fibers: class, name, and 16 feature columns.")
print("\nPreview:")
print(f"Matrix shape: {df_result.shape}; see data/reference_features_en.csv for English labels.")

output_path = str(Path(__file__).resolve().parent / "outputs" / "coded_features.xlsx")
Path(output_path).parent.mkdir(parents=True, exist_ok=True)
df_result.to_excel(output_path, index=False)
print(f"\nSaved: {output_path}")
