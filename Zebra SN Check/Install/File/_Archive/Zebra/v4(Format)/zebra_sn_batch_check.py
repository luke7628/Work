import os
import pandas as pd
import requests
import json
from datetime import datetime
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.styles import Alignment
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib3
from tqdm import tqdm
from pathlib import Path
import multiprocessing
from colorama import init, Fore
from traceback import format_exc

# Initialize
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
init(autoreset=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FOLDER = os.path.join(BASE_DIR, "SN_to_be_check")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "SN_Checked")
today_str = datetime.now().strftime("%Y-%m-%d")
RETRY_COUNT = 3
MAX_WORKERS = multiprocessing.cpu_count() * 2

print(f"{Fore.CYAN}Detected {multiprocessing.cpu_count()} CPU cores. Using {MAX_WORKERS} threads.")

def is_valid_sn(sn):
    sn = str(sn).strip().upper()
    return sn and sn not in ["HIDDEN", "N/A"] and "VM3" not in sn

def extract_serials(file_path):
    try:
        if file_path.lower().endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = [line.strip().upper() for line in f if is_valid_sn(line)]
                return list(set(lines))
        elif file_path.lower().endswith('.xls'):
            dfs = []
            for sheet in ['Assets', 'PM']:
                try:
                    df = pd.read_excel(file_path, sheet_name=sheet, usecols=[3], skiprows=1, engine='xlrd')
                    dfs.append(df)
                except:
                    continue
            combined = pd.concat(dfs, ignore_index=True)
            return list(set(combined.dropna()[combined.columns[0]].astype(str).str.strip().str.upper().tolist()))
        else:
            dfs = []
            for sheet in ['Assets', 'PM']:
                try:
                    df = pd.read_excel(file_path, sheet_name=sheet, usecols='D', skiprows=1, engine='openpyxl')
                    dfs.append(df)
                except:
                    continue
            combined = pd.concat(dfs, ignore_index=True)
            return list(set(combined.dropna()[combined.columns[0]].astype(str).str.strip().str.upper().tolist()))
    except Exception as e:
        print(f"{Fore.YELLOW}[WARN] Could not extract SNs from {file_path}: {e}")
        return []

def query_sn(sn):
    url = "https://supportcommunity.zebra.com:443/s/sfsites/aura?r=3&other.RMAR2_Aura_CaseExtract_CCOM.serialCalloutEVM=1"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"
    }
    data = {
        "message": json.dumps({
            "actions": [{
                "id": "210;a",
                "descriptor": "apex://RMAR2_Aura_CaseExtract_CCOM/ACTION$serialCalloutEVM",
                "callingDescriptor": "markup://c:RMAR2_WarrantyCheck",
                "params": {"serialNumber": sn}
            }]
        }),
        "aura.context": json.dumps({
            "mode": "PROD",
            "fwuid": "YeF9IbuOAuhiq8yQ65xJFA",
            "app": "siteforce:communityApp",
            "loaded": {
                "APPLICATION@markup://siteforce:communityApp": "vWooY-QygCWQvHP4L_Kncg"
            },
            "dn": [], "globals": {}, "uad": False
        }),
        "aura.pageURI": "/s/warrantycheck?language=en_US",
        "aura.token": "undefined"
    }
    for attempt in range(RETRY_COUNT):
        try:
            r = requests.post(url, headers=headers, data=data, verify=False, timeout=10)
            resp = r.json()
            actions = resp.get("actions", [])
            if not actions or "returnValue" not in actions[0]:
                return [{"SerialNumber": sn, "Status": "INVALID STRUCTURE", "Product": "", "Warranty Start": "", "Warranty End": "", "ErrorDetails": "Missing returnValue"}]
            assets = actions[0]["returnValue"].get("ListOfZEBSerialNumber", {}).get("Asset", [])
            if not assets:
                return [{"SerialNumber": sn, "Status": "NOT FOUND", "Product": "", "Warranty Start": "", "Warranty End": "", "ErrorDetails": ""}]
            result = []
            for asset in assets:
                serial = asset.get("SerialNumber", sn)
                product = asset.get("Product", "")
                status = asset.get("Status", "")
                start = asset.get("WarrantyStartDate", "")
                end = asset.get("WarrantyEndDate", "")
                entitlements = asset.get("ListOfServiceDetails", {}).get("ServiceDetails", [])
                if not entitlements:
                    result.append({
                        "SerialNumber": serial,
                        "Product": product,
                        "Status": status,
                        "Warranty Start": start,
                        "Warranty End": end,
                        "Entitlement Type": "",
                        "Entitlement Start": "",
                        "Entitlement End": "",
                        "ErrorDetails": ""
                    })
                else:
                    for ent in entitlements:
                        result.append({
                            "SerialNumber": serial,
                            "Product": product,
                            "Status": status,
                            "Warranty Start": start,
                            "Warranty End": end,
                            "Entitlement Type": ent.get("Type_x", ""),
                            "Entitlement Start": ent.get("EntitlementStartDate", ""),
                            "Entitlement End": ent.get("EntitlementEndDate", ""),
                            "ErrorDetails": ""
                        })
            return result
        except:
            if attempt == RETRY_COUNT - 1:
                return [{"SerialNumber": sn, "Status": "ERROR", "Product": "", "Warranty Start": "", "Warranty End": "", "Entitlement Type": "", "Entitlement Start": "", "Entitlement End": "", "ErrorDetails": format_exc()}]

def run_parallel_query(sn_list):
    results = []
    success_count = 0
    error_count = 0
    invalid_count = 0
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(query_sn, sn): sn for sn in sn_list}
        for future in tqdm(as_completed(futures), total=len(futures), desc="Checking SNs", ncols=100, unit="SN"):
            res = future.result()
            results.extend(res)
            status_set = {r.get("Status") for r in res}
            if "ERROR" in status_set:
                error_count += 1
            elif "NOT FOUND" in status_set or "INVALID STRUCTURE" in status_set:
                invalid_count += 1
            else:
                success_count += 1
    print(f"{Fore.GREEN}✔ Successful: {success_count}")
    print(f"{Fore.YELLOW}• Invalid/Not Found: {invalid_count}")
    print(f"{Fore.RED}✘ Errors: {error_count}")
    return results

def auto_adjust_column_width(ws):
    for col in ws.columns:
        max_length = 0
        col_letter = col[0].column_letter
        for cell in col:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max_length + 2
    for cell in ws[1]:
        cell.alignment = Alignment(horizontal="center")

def save_to_excel(data, out_path):
    df = pd.DataFrame(data)
    wb = Workbook()
    ws = wb.active
    ws.title = "Results"
    for r in dataframe_to_rows(df, index=False, header=True):
        ws.append(r)
    if ws.max_row > 1:
        table = Table(displayName="SNTable", ref=f"A1:{chr(64 + ws.max_column)}{ws.max_row}")
        style = TableStyleInfo(name="TableStyleMedium9", showRowStripes=True)
        table.tableStyleInfo = style
        ws.add_table(table)
    auto_adjust_column_width(ws)
    wb.save(out_path)

def main():
    os.makedirs(INPUT_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    files = [f for f in os.listdir(INPUT_FOLDER) if f.lower().endswith(('.txt', '.xlsx', '.xls')) and not f.startswith("~$")]
    for file in files:
        full_path = os.path.join(INPUT_FOLDER, file)
        serials = extract_serials(full_path)
        if not serials:
            continue
        print(f"{Fore.CYAN}\nProcessing {file} with {len(serials)} SNs...")
        results = run_parallel_query(serials)
        out_file = f"Reviewed_{Path(file).stem}_{today_str}.xlsx"
        save_to_excel(results, os.path.join(OUTPUT_FOLDER, out_file))
        print(f"{Fore.GREEN}Saved to: {out_file}\n")

if __name__ == "__main__":
    main()
