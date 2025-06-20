import os
from openpyxl import load_workbook

# 获取脚本自身所在的文件夹
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FOLDER = BASE_DIR         # 脚本就在 To_Be_Check 里
OUTPUT_FILE = os.path.join(BASE_DIR, 'all_sns.txt')

all_sns = []
for filename in os.listdir(INPUT_FOLDER):
    if filename.lower().endswith('.xlsx') and filename != os.path.basename(__file__):
        filepath = os.path.join(INPUT_FOLDER, filename)
        wb = load_workbook(filepath, read_only=True, data_only=True)
        ws = wb.active
        for row in ws.iter_rows(min_row=2, min_col=4, max_col=4, values_only=True):
            val = row[0]
            if val:
                s = str(val).strip()
                if s and s.upper() not in ('N/A', 'HIDDEN'):
                    all_sns.append(s)
        wb.close()

with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    for sn in all_sns:
        f.write(sn + '\n')

print(f'提取完成，共 {len(all_sns)} 条 SN，已保存到 {OUTPUT_FILE}')
