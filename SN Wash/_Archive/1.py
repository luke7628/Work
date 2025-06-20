import os
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

# 高亮色
fill_green = PatternFill(fill_type="solid", fgColor="CCFFCC")  # 淡绿色
fill_red = PatternFill(fill_type="solid", fgColor="FFCCCC")    # 淡红色
fill_yellow = PatternFill(fill_type="solid", fgColor="FFFF99") # 黄色

def normalize_sn(sn):
    if isinstance(sn, str) and sn[:1].upper() == 'S':
        return sn[1:]
    return sn

def find_file_pairs(directory):
    raws = [f for f in os.listdir(directory) if f.endswith('_Raw.xlsx')]
    pairs = []
    for raw in raws:
        base = raw[:-8]  # 去掉 _Raw.xlsx
        re = f'{base}_Re.xlsx'
        if re in os.listdir(directory):
            pairs.append((os.path.join(directory, raw), os.path.join(directory, re), base))
    return pairs

def process_pair(raw_file, re_file, base_name, output_dir):
    # 读取数据
    df_raw = pd.read_excel(raw_file)
    df_re = pd.read_excel(re_file)

    # SN去S
    df_raw['norm_sn'] = df_raw.iloc[:,3].apply(normalize_sn)
    df_raw['PN'] = df_raw.iloc[:,2]
    df_raw['Model'] = df_raw.iloc[:,1]
    df_re['norm_sn'] = df_re.iloc[:,0].apply(normalize_sn)
    df_re['PN'] = df_re.iloc[:,1]

    # 检查重复
    dup_sn = df_raw['norm_sn'][df_raw['norm_sn'].duplicated()].unique()

    # 按norm_sn合并
    merged = pd.merge(df_raw[['norm_sn', 'PN']], df_re[['norm_sn', 'PN']], on='norm_sn', how='outer', suffixes=('_Raw', '_Re'))

    # 判断匹配
    merged['Match'] = merged['PN_Raw'] == merged['PN_Re']
    merged['norm_sn'] = merged['norm_sn'].astype(str)

    # 标注重复
    merged['Duplicate_in_Raw'] = merged['norm_sn'].isin(dup_sn)

    # 检查Model分组唯一性
    group_report = []
    for model, group in df_raw.groupby('Model'):
        sn_unique = group['norm_sn'].nunique()
        pn_unique = group['PN'].nunique()
        if sn_unique != pn_unique or sn_unique == 1:
            group_report.append([model, sn_unique, pn_unique])
    group_report_df = pd.DataFrame(group_report, columns=['Model', 'Unique_SN', 'Unique_PN'])

    # 保存为Excel，进行高亮
    out_path = os.path.join(output_dir, f"{base_name}_Checked.xlsx")
    with pd.ExcelWriter(out_path, engine='openpyxl') as writer:
        merged_out = merged[['norm_sn', 'PN_Raw', 'PN_Re', 'Match', 'Duplicate_in_Raw']]
        merged_out.rename(columns={
            'norm_sn': 'SN', 'PN_Raw': 'Raw_PN', 'PN_Re': 'Re_PN', 'Match': 'Matched', 'Duplicate_in_Raw': 'SN_DuplicateInRaw'
        }, inplace=True)
        merged_out.to_excel(writer, index=False, sheet_name="PN_Comparison")
        group_report_df.to_excel(writer, index=False, sheet_name="Model_Group_Report")

    # 用openpyxl做颜色标注
    wb = load_workbook(out_path)
    ws = wb["PN_Comparison"]
    for i, row in enumerate(ws.iter_rows(min_row=2, max_col=5, max_row=ws.max_row), start=2):
        # 匹配标色
        if ws[f'D{i}'].value is True:
            for cell in row[:4]:
                cell.fill = fill_green
        else:
            for cell in row[:4]:
                cell.fill = fill_red
        # 重复标色
        if ws[f'E{i}'].value:
            for cell in row[:5]:
                cell.fill = fill_yellow
    wb.save(out_path)
    print(f"已处理：{base_name}_Checked.xlsx")

def main():
    folder = os.getcwd()
    pairs = find_file_pairs(folder)
    if not pairs:
        print("未找到成对的 *_Raw.xlsx 和 *_Re.xlsx 文件！")
        return
    for raw, re, base in pairs:
        process_pair(raw, re, base, folder)
    print("全部比对完成！")

if __name__ == "__main__":
    main()
