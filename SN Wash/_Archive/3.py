import os
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

# Fill colors for highlighting
fill_green = PatternFill(fill_type="solid", fgColor="CCFFCC")  # Light green for match
fill_red = PatternFill(fill_type="solid", fgColor="FFCCCC")    # Light red for mismatch
fill_yellow = PatternFill(fill_type="solid", fgColor="FFFF99") # Yellow for duplicate SN

def normalize_sn(sn):
    """Remove first S or s if present."""
    if isinstance(sn, str) and sn[:1].upper() == 'S':
        return sn[1:]
    return sn

def find_matching_pairs(directory):
    """Find all file pairs ending with _Raw.xlsx and _Re.xlsx."""
    raw_files = [f for f in os.listdir(directory) if f.endswith('_Raw.xlsx')]
    pairs = []
    for raw_file in raw_files:
        prefix = raw_file[:-9]  # Remove '_Raw.xlsx'
        re_file = f"{prefix}_Re.xlsx"
        if re_file in os.listdir(directory):
            pairs.append((os.path.join(directory, raw_file), os.path.join(directory, re_file), prefix))
    return pairs

def autofit_columns(workbook):
    """Auto-fit all columns in all worksheets."""
    for ws in workbook.worksheets:
        for column_cells in ws.columns:
            max_length = 0
            column = column_cells[0].column_letter  # Get the column name
            for cell in column_cells:
                try:
                    if cell.value:
                        cell_length = len(str(cell.value))
                        if cell_length > max_length:
                            max_length = cell_length
                except Exception:
                    pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column].width = adjusted_width

def process_pair(raw_path, re_path, prefix, output_dir):
    # Load Raw and Re Excel files
    df_raw = pd.read_excel(raw_path)
    df_re = pd.read_excel(re_path)

    # Normalize SNs (ignore first S or s)
    df_raw['norm_sn'] = df_raw.iloc[:, 3].apply(normalize_sn)  # D column (SN)
    df_raw['PN'] = df_raw.iloc[:, 2]                           # C column (PN)
    df_raw['Model'] = df_raw.iloc[:, 1]                        # B column (Model)
    df_re['norm_sn'] = df_re.iloc[:, 0].apply(normalize_sn)    # A column (SN)
    df_re['PN'] = df_re.iloc[:, 1]                             # B column (PN)

    # Find duplicate SNs in Raw (ignoring first S)
    duplicate_sns = df_raw['norm_sn'][df_raw['norm_sn'].duplicated()].unique()

    # Merge Raw and Re by norm_sn
    merged = pd.merge(
        df_raw[['norm_sn', 'PN']],
        df_re[['norm_sn', 'PN']],
        on='norm_sn', how='outer', suffixes=('_Raw', '_Re')
    )

    # Check if PN matches
    merged['Match'] = merged['PN_Raw'] == merged['PN_Re']
    merged['Duplicate_in_Raw'] = merged['norm_sn'].isin(duplicate_sns)

    # Model group uniqueness analysis (Raw file only)
    model_group_data = []
    model_pn_detail = []
    for model, group in df_raw.groupby('Model'):
        sn_unique = group['norm_sn'].nunique()
        pn_unique = group['PN'].nunique()
        model_group_data.append([model, sn_unique, pn_unique])
        pn_counts = group['PN'].value_counts().to_dict()
        for pn, count in pn_counts.items():
            model_pn_detail.append([model, pn, count])
    model_group_df = pd.DataFrame(model_group_data, columns=['Model', 'Unique_SN', 'Unique_PN'])
    model_pn_detail_df = pd.DataFrame(model_pn_detail, columns=['Model', 'PN', 'Count'])

    # Output Excel file
    output_path = os.path.join(output_dir, f"{prefix}_Checked.xlsx")
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        merged_out = merged[['norm_sn', 'PN_Raw', 'PN_Re', 'Match', 'Duplicate_in_Raw']].rename(
            columns={
                'norm_sn': 'SN',
                'PN_Raw': 'Raw_PN',
                'PN_Re': 'Re_PN',
                'Match': 'Matched',
                'Duplicate_in_Raw': 'SN_DuplicateInRaw'
            }
        )
        merged_out.to_excel(writer, index=False, sheet_name="PN_Comparison")
        model_group_df.to_excel(writer, index=False, sheet_name="Model_Group_Uniqueness")
        model_pn_detail_df.to_excel(writer, index=False, sheet_name="Model_PN_Detail")

    # Highlight results in output Excel
    wb = load_workbook(output_path)
    ws = wb["PN_Comparison"]
    for i, row in enumerate(ws.iter_rows(min_row=2, max_col=5, max_row=ws.max_row), start=2):
        # Color for match/mismatch
        if ws[f'D{i}'].value is True:
            for cell in row[:4]:
                cell.fill = fill_green
        else:
            for cell in row[:4]:
                cell.fill = fill_red
        # Color for duplicates
        if ws[f'E{i}'].value:
            for cell in row[:5]:
                cell.fill = fill_yellow

    # Auto-fit columns for all worksheets
    autofit_columns(wb)
    wb.save(output_path)
    print(f"Checked file generated: {prefix}_Checked.xlsx")

def main():
    folder = os.getcwd()
    pairs = find_matching_pairs(folder)
    if not pairs:
        print("No matching file pairs found in this folder!")
        return
    for raw_path, re_path, prefix in pairs:
        process_pair(raw_path, re_path, prefix, folder)
    print("All comparisons completed. Please check the _Checked.xlsx files.")

if __name__ == "__main__":
    main()
