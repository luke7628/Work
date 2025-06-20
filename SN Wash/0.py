import os
import re
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo
from datetime import datetime

_sn_pattern = re.compile(r'^S\d+$')

# ========== CONFIG ==========
BASE_DIR = os.getcwd()
RAW_FOLDER = os.path.join(BASE_DIR, "To_Be_Check")
DATA_FOLDER = os.path.join(BASE_DIR, "Data")
LOG_FOLDER = os.path.join(BASE_DIR, "Logs")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "WWS_Report_Checked")

SYTELINE_FILE = os.path.join(DATA_FOLDER, "Syteline.xlsx")
ZEBRA_FILE = os.path.join(DATA_FOLDER, "Zebra.xlsx")
LOG_FILE = os.path.join(LOG_FOLDER, "check_log.txt")

MAX_COL_WIDTH = 50

# Colors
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
        if _sn_pattern.match(sn):
            return sn[1:]
    return sn

def load_syteline_data():
    if not os.path.exists(SYTELINE_FILE):
        log(f"[WARNING] {SYTELINE_FILE} not found. Skipping Syteline reference.")
        return pd.DataFrame()
    df = pd.read_excel(SYTELINE_FILE)
    df[df.columns[0]] = df[df.columns[0]].astype(str).str.strip()
    df['norm_sn'] = df[df.columns[0]].apply(normalize_sn)

    df = df.drop_duplicates(subset='norm_sn', keep='first')
    df['Syteline_PN'] = df.iloc[:, 4].astype(str).str.replace('HONEYWELL', '', case=False, regex=True)\
                                               .str.replace('ZEBRA', '', case=False, regex=True).str.strip()
    df['Syteline_SN'] = df.iloc[:, 22]
    df['Syteline_Site'] = (
    df.iloc[:, 2]
      .astype(str)
      .str.replace(r'WOOLWORTHS|GROUP|LIMITED|NEW ZEALAND|HORNBY|CHRISTCHURCH',
                   '',
                   case=False,
                   regex=True)
      .str.replace('-', '', regex=False)
      .str.strip()
)
    return df[['norm_sn', 'Syteline_PN', 'Syteline_SN', 'Syteline_Site']]

def load_zebra_reference():
    if not os.path.exists(ZEBRA_FILE):
        log(f"[ERROR] {ZEBRA_FILE} not found. Cannot continue without Zebra reference.")
        return pd.DataFrame()
    df = pd.read_excel(ZEBRA_FILE)
    df[df.columns[0]] = df[df.columns[0]].astype(str).str.strip()
    df['norm_sn'] = df[df.columns[0]].apply(normalize_sn)
    df['Zebra_PN'] = df.iloc[:, 1]
    return df[['norm_sn', 'Zebra_PN']]

def autofit_columns(workbook):
    for ws in workbook.worksheets:
        for col in ws.columns:
            max_length = max((len(str(cell.value)) if cell.value else 0) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_length + 2, MAX_COL_WIDTH)

def apply_formatting(wb):
    ws = wb["PN_Comparison"]
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    ignore_list = {
        "HIDDEN", "REMOVED", "No Serial number", "MISSING",
        "Unreadable", "erial number missing", "Serial number missing",
        "Serial Number not visible", "erial Number not visible"
    }

    sn_counts = {}
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=1):
        sn = row[0].value
        if sn:
            sn_counts[sn] = sn_counts.get(sn, 0) + 1

    for i in range(2, ws.max_row + 1):
        sn = ws[f'A{i}'].value
        if sn in ignore_list:
            continue

        raw_pn = ws[f'B{i}'].value     
        zebra_pn = ws[f'D{i}'].value    
        syt_mn = ws[f'G{i}'].value      

        target_cells = [ws[f"{col}{i}"] for col in list("ABCDEF")]
        if raw_pn == zebra_pn or raw_pn == syt_mn:
            for cell in target_cells:
                cell.fill = fill_green
        else:
            for cell in target_cells:
                cell.fill = fill_red

        if raw_pn == zebra_pn and syt_mn not in (None, "", "N/A") and syt_mn != raw_pn:
            ws[f'G{i}'].fill = fill_red

        if sn_counts.get(sn, 0) > 1:
            for cell in target_cells:
                cell.fill = fill_yellow

    autofit_columns(wb)
    return wb


def process_raw_file(raw_file, zebra_df, syteline_df):
    filename = os.path.basename(raw_file)
    df_raw = pd.read_excel(raw_file)
    sn_col = df_raw.columns[3]
    df_raw[sn_col] = df_raw[sn_col].astype(str).str.strip()
    df_raw['norm_sn'] = df_raw[sn_col].apply(normalize_sn)
    invalid_markers = {
        'unknown',
        'serial number not visible',
        'no serial number',
        'missing',
        'unreadable',
        'hidden',
        'removed'
    }
    mask_invalid = (
        df_raw['norm_sn'].str.lower().isin(invalid_markers)
        | df_raw['norm_sn'].str.lower().str.contains('|'.join(invalid_markers))
    )
    df_raw = df_raw[~mask_invalid]
    df_raw['Raw_PN'] = df_raw.iloc[:, 2]
    df_raw['Model'] = df_raw.iloc[:, 1]

    merged = pd.merge(df_raw[['norm_sn', 'Raw_PN', 'Model']], zebra_df, on='norm_sn', how='left')
    merged['Matched'] = merged['Raw_PN'] == merged['Zebra_PN']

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
        pn_unique = group['Raw_PN'].nunique()
        model_group_data.append([model, sn_unique, pn_unique])
        for pn, count in group['Raw_PN'].value_counts().items():
            model_pn_detail.append([model, pn, count])

    summary_stats = {
        "Raw_File": filename,
        "Total_SN": len(merged),
        "Matched": merged["Matched"].sum(),
        "Mismatched": (~merged["Matched"]).sum(),
        "Duplicate_SN_Estimate": merged['norm_sn'].duplicated().sum(),
        "Missing_Syteline": (merged["Syteline_PN"] == "N/A").sum()
    }
    log(f"[{filename}] Stats: {summary_stats}")

    timestamp = datetime.now().strftime('%Y%m%d_%H%M')
    output_file = os.path.join(OUTPUT_FOLDER, f"{os.path.splitext(filename)[0]}_Checked_{timestamp}.xlsx")
    merged.rename(columns={'norm_sn': 'SN',
                           'Syteline_SN': 'Syteline_MN'},
                  inplace=True)

    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        merged.to_excel(writer, index=False, sheet_name="PN_Comparison")
        pd.DataFrame(model_group_data, columns=['Model', 'Unique_SN', 'Unique_PN']).to_excel(writer, index=False, sheet_name="Model_Group_Uniqueness")
        pd.DataFrame(model_pn_detail, columns=['Model', 'PN', 'Count']).to_excel(writer, index=False, sheet_name="Model_PN_Detail")
        pd.DataFrame([summary_stats]).to_excel(writer, index=False, sheet_name="Summary")

    wb = load_workbook(output_file)
    wb = apply_formatting(wb)
    wb.save(output_file)
    log(f"[{filename}] Output saved to: {output_file}")

def main():
    os.makedirs(LOG_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    raw_files = [os.path.join(RAW_FOLDER, f) for f in os.listdir(RAW_FOLDER) if f.endswith('.xlsx')]
    if not raw_files:
        log("No raw files found in To_Be_Check folder.")
        return

    zebra_df = load_zebra_reference()
    if zebra_df.empty:
        return
    syteline_df = load_syteline_data()
    for raw_file in raw_files:
        process_raw_file(raw_file, zebra_df, syteline_df)

    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write(f"Log created at {datetime.now()}\n\n")
        f.write('\n'.join(log_lines))
    log("All processing complete. Log saved.")

if __name__ == "__main__":
    main()
