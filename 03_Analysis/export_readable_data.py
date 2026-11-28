"""Export English reading tables without changing the Chinese coding inputs.

English descriptions are the application's existing display translations.
They are not inputs to regular-expression matching. This utility reads literal
data definitions without importing or launching the desktop application.
"""
from pathlib import Path
import ast
import csv
import re

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / '02_Source' / 'FiberQuant.py'
DATA = ROOT / 'data'
FEATURES = [
    'red_purple', 'yellow_brown', 'blue_violet', 'width_variation',
    'cross_marking_prominence', 'lumen_prominence', 'pointed_ends',
    'blunt_ends', 'branched_ends', 'pit_prominence', 'fibrillation',
    'bulbous_swelling', 'calcium_oxalate', 'vessels', 'sieve_tubes',
    'translucent_membrane_prominence',
]
DETAILS = [
    'color', 'morphology', 'surface_markings', 'lumen', 'end_shape',
    'translucent_membrane', 'pit_morphology', 'fibrillation',
    'bulbous_swelling', 'associated_cells', 'non_cellular_inclusions',
]
SOURCE_FIELDS = [
    '颜色', '纤维形态', '表面纹理', '细胞腔', '端部形态', '胶质膜',
    '纹孔形态', '分丝帚化', '球状膨大', '杂细胞', '非细胞杂质',
]
DIMENSIONS = [
    ('mean_length', '长度_平均值'), ('maximum_length', '长度_最大值'),
    ('minimum_length', '长度_最小值'), ('length_width_ratio', '长宽比'),
    ('mean_width', '宽度_平均值'), ('maximum_width', '宽度_最大值'),
    ('minimum_width', '宽度_最小值'),
]


def read_constants():
    wanted = {'FIBER_NAME_EN', 'FIBER_LATIN', 'CATEGORY_EN', 'FIBER_DESC_EN',
              'FIBER_FULL_DATA', 'QUANT_DATA', 'FEAT_COLS', 'LEVEL2_DIAG_DATA'}
    values = {}
    for node in ast.parse(SOURCE.read_text(encoding='utf-8-sig')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            name = node.targets[0]
            if isinstance(name, ast.Name) and name.id in wanted:
                values[name.id] = ast.literal_eval(node.value)
    assert set(values) == wanted
    return values


def write_table(name, columns, rows):
    DATA.mkdir(exist_ok=True)
    with (DATA / name).open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)


def main():
    v = read_constants()
    names, latin, classes = (v[k] for k in ('FIBER_NAME_EN', 'FIBER_LATIN', 'CATEGORY_EN'))
    features, descriptions, mapping = [], [], []
    for category, name, codes in v['QUANT_DATA']:
        identity = [names[name], latin[name], classes[category]]
        features.append(identity + codes)
        measurements = [v['FIBER_FULL_DATA'][name][key] for _, key in DIMENSIONS]
        translated = [v['FIBER_DESC_EN'][name][key] for key in SOURCE_FIELDS]
        descriptions.append(identity + measurements + translated)
        stem = re.sub(r'[^a-z0-9]+', '_', names[name].lower()).strip('_')
        mapping.append([names[name], latin[name], name, category, stem + '.png'])
    write_table('reference_features_en.csv', ['fiber_name', 'scientific_name', 'fiber_class', *FEATURES], features)
    write_table('reference_descriptions_en.csv', ['fiber_name', 'scientific_name', 'fiber_class', *(label for label, _ in DIMENSIONS), *DETAILS], descriptions)
    write_table('fiber_name_mapping.csv', ['fiber_name', 'scientific_name', 'source_name_zh', 'source_class_zh', 'image_file'], mapping)
    write_table('diagnostic_features_en.csv',
                ['fiber_name', 'scientific_name', 'fiber_class', 'sclereids', 'reticulate_walled_cells', 'wood_rays', 'epidermal_cells'],
                [[names[name], latin[name], classes[category], *codes] for name, category, *codes in v['LEVEL2_DIAG_DATA']])
    write_table('feature_dictionary.csv', ['feature', 'source_column_zh', 'allowed_codes'],
                [[en, zh, '0/1' if i in (0, 1, 2, 6, 7, 8, 11, 12, 13, 14) else '0/1/2']
                 for i, (en, zh) in enumerate(zip(FEATURES, v['FEAT_COLS']))])
    print('Exported English reading tables and source-key mappings to:', DATA)


if __name__ == '__main__':
    main()
