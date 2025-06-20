import os
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter
from datetime import datetime

# ========== CONFIGURATION ==========
SYTELINE_FILE = "Syteline.xlsx"
LOG_FILE = "check_log.txt"
MAX_COL_WIDTH = 50  # Max Excel column width

# Fill colors
fill_green = PatternFill(fill_type="solid", fgColor="CCFFCC")  # Match
fill_red = PatternFill(fill_type="solid", fgColor="FFCCCC")    # Mismatch
fill_yellow = PatternFill(fill_type="solid", fgColor="FFFF99") # Duplicate

log_lines = []

def log(message):
    print(message)
    log_lines.append(message)

def normalize_sn(sn):
    if isinstance(sn, str):
        sn = sn.strip()
        if sn[:1].upper() == 'S':
            return sn[1:]
    return sn

def load_syteline_data():
    if not os.path.exists(SYTELINE_FILE):
        log(f"[WARNING] {SYTELINE_FILE} not found. Skipping reference enrichment.")
        return pd.DataFrame()
    df = pd.read_excel(SYTELINE_FILE)
    df['norm_sn'] = df.iloc[:, 0].astype(str).apply(normalize_sn)
    df['Syteline_PN'] = df.iloc[:, 4].astype(str).str.replace('HONEYWELL', '', case=False, regex=True)\
                                               .str.replace('ZEBRA', '', case=False, regex=True).str.strip()
    df['Syteline_SN'] = df.iloc[:, 22]
    df['Syteline_Site'] = df.iloc[:, 2].astype(str)\
        .str.replace('WOOLWORTHS GROUP LIMITED', '', case=False)\
        .str.replace('-', '', regex=False).str.strip()
    return df[['norm_sn', 'Syteline_PN', 'Syteline_SN', 'Syteline_Site']]

def autofit_columns(workbook):
    for ws in workbook.worksheets:
        for column_cells in ws.columns:
            max_length = 0
            column = column_cells[0].column_letter
            for cell in column_cells:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass
            ws.column_dimensions[column].width = min(max_length + 2, MAX_COL_WIDTH)

def find_matching_pairs(directory):
    raw_files = [f for f in os.listdir(directory) if f.endswith('_Raw.xlsx')]
    pairs = []
    for raw_file in raw_files:
        prefix = raw_file[:-9]
        re_file = f"{prefix}_Re.xlsx"
        if re_file in os.listdir(directory):
            pairs.append((os.path.join(directory, raw_file), os.path.join(directory, re_file), prefix))
    return pairs

def process_pair(raw_path, re_path, prefix, output_dir, syteline_df):
    df_raw = pd.read_excel(raw_path)
    df_re = pd.read_excel(re_path)

    df_raw['norm_sn'] = df_raw.iloc[:, 3].astype(str).apply(normalize_sn)
    df_raw['PN'] = df_raw.iloc[:, 2]
    df_raw['Model'] = df_raw.iloc[:, 1]
    df_re['norm_sn'] = df_re.iloc[:, 0].astype(str).apply(normalize_sn)
    df_re['PN'] = df_re.iloc[:, 1]

    duplicate_sns = df_raw['norm_sn'][df_raw['norm_sn'].duplicated()].unique()

    merged = pd.merge(df_raw[['norm_sn', 'PN']], df_re[['norm_sn', 'PN']],
                      on='norm_sn', how='outer', suffixes=('_Raw', '_Re'))
    merged['Matched'] = merged['PN_Raw'] == merged['PN_Re']
    merged['SN_DuplicateInRaw'] = merged['norm_sn'].isin(duplicate_sns)

    if not syteline_df.empty:
        merged = pd.merge(merged, syteline_df, on='norm_sn', how='left')
        merged[['Syteline_PN', 'Syteline_SN', 'Syteline_Site']] = merged[
            ['Syteline_PN', 'Syteline_SN', 'Syteline_Site']].fillna("N/A")
    else:
        merged['Syteline_PN'] = merged['Syteline_SN'] = merged['Syteline_Site'] = "N/A"

    model_group_data = []
    model_pn_detail = []
    for model, group in df_raw.groupby('Model'):
        sn_unique = group['norm_sn'].nunique()
        pn_unique = group['PN'].nunique()
        model_group_data.append([model, sn_unique, pn_unique])
        for pn, count in group['PN'].value_counts().items():
            model_pn_detail.append([model, pn, count])

    model_group_df = pd.DataFrame(model_group_data, columns=['Model', 'Unique_SN', 'Unique_PN'])
    model_pn_detail_df = pd.DataFrame(model_pn_detail, columns=['Model', 'PN', 'Count'])

    summary_stats = {
        "Total_SN": len(merged),
        "Matched": merged["Matched"].sum(),
        "Mismatched": (~merged["Matched"]).sum(),
        "Duplicates_in_Raw": merged["SN_DuplicateInRaw"].sum(),
        "Missing_Syteline": (merged["Syteline_PN"] == "N/A").sum()
    }
    log(f"[{prefix}] Stats: {summary_stats}")

    output_path = os.path.join(output_dir, f"{prefix}_Checked.xlsx")
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        merged.rename(columns={'norm_sn': 'SN'}).to_excel(writer, index=False, sheet_name="PN_Comparison")
        model_group_df.to_excel(writer, index=False, sheet_name="Model_Group_Uniqueness")
        model_pn_detail_df.to_excel(writer, index=False, sheet_name="Model_PN_Detail")
        pd.DataFrame([summary_stats]).to_excel(writer, index=False, sheet_name="Summary")

    wb = load_workbook(output_path)
    ws = wb["PN_Comparison"]
    for i, row in enumerate(ws.iter_rows(min_row=2, max_row=ws.max_row), start=2):
        match_val = ws[f'D{i}'].value
        dup_val = ws[f'E{i}'].value
        for cell in row[:4]:
            if match_val is True:
                cell.fill = fill_green
            elif match_val is False:
                cell.fill = fill_red
        if dup_val is True:
            for cell in row[:5]:
                cell.fill = fill_yellow

    autofit_columns(wb)
    wb.save(output_path)
    log(f"[{prefix}] Output written to {output_path}")

def main():
    folder = os.getcwd()
    syteline_df = load_syteline_data()
    pairs = find_matching_pairs(folder)
    if not pairs:
        log("No matching file pairs found.")
    else:
        for raw_path, re_path, prefix in pairs:
            process_pair(raw_path, re_path, prefix, folder, syteline_df)
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write(f"Log created on {datetime.now()}\n\n")
        f.write('\n'.join(log_lines))
    log("All comparisons complete. Log file saved as check_log.txt")

if __name__ == "__main__":
    main()
