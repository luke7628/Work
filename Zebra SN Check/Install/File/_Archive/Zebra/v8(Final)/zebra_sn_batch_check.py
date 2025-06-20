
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
from colorama import init, Fore
from traceback import format_exc

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
init(autoreset=True)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
INPUT_FOLDER = os.path.join(BASE_DIR, "SN_To_Be_Check")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "SN_Checked")
today_str = datetime.now().strftime("%Y-%m-%d")
RETRY_COUNT = 3
MAX_WORKERS = 50

def is_valid_sn(sn):
    sn = str(sn).strip().upper()
    return sn and sn not in ["HIDDEN", "N/A"] and "VM3" not in sn

def extract_serials(file_path):
    try:
        dfs = []
        if file_path.lower().endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = [line.strip().upper() for line in f if is_valid_sn(line)]
                return list(set(lines))
        elif file_path.lower().endswith('.xls'):
            engine = 'xlrd'
        else:
            engine = 'openpyxl'

        for sheet in ['Assets', 'PM']:
            try:
                df = pd.read_excel(file_path, sheet_name=sheet, usecols='D', engine=engine)
                dfs.append(df)
            except Exception as e:
                print(f"[WARN] Cannot read {sheet} in {os.path.basename(file_path)}: {e}")
                continue

        combined = pd.concat(dfs, ignore_index=True)
        raw_serials = combined.dropna()[combined.columns[0]].astype(str).str.strip().str.upper().tolist()
        valid_serials = [sn for sn in raw_serials if is_valid_sn(sn)]
        print(f"[INFO] {os.path.basename(file_path)}: Loaded {len(raw_serials)} SNs, Valid SNs: {len(valid_serials)}")
        return list(set(valid_serials))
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
                return [{"SerialNumber": sn, "Status": "INVALID STRUCTURE"}]
            assets = actions[0]["returnValue"].get("ListOfZEBSerialNumber", {}).get("Asset", [])
            if not assets:
                return [{"SerialNumber": sn, "Status": "NOT FOUND"}]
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
                        "Entitlement End": ""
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
                            "Entitlement End": ent.get("EntitlementEndDate", "")
                        })
            return result
        except:
            if attempt == RETRY_COUNT - 1:
                return [{"SerialNumber": sn, "Status": "ERROR", "ErrorDetails": format_exc()}]

def run_parallel_query(sn_list):
    seen = set()
    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(query_sn, sn): sn for sn in sn_list}
        for future in tqdm(as_completed(futures), total=len(futures), desc="Checking SNs", ncols=100):
            for r in future.result():
                if r.get("Status") != "NOT FOUND":
                    key = tuple(r.items())
                    if key not in seen:
                        seen.add(key)
                        results.append(r)
    return results


def group_entitlements_horizontally(data):
    grouped = {}
    for entry in data:
        key = (entry['SerialNumber'], entry['Product'], entry['Status'], entry['Warranty Start'], entry['Warranty End'])
        if key not in grouped:
            grouped[key] = []
        grouped[key].append({
            "Entitlement Type": entry.get("Entitlement Type", ""),
            "Entitlement Start": entry.get("Entitlement Start", ""),
            "Entitlement End": entry.get("Entitlement End", "")
        })
    
    final_rows = []
    for key, ent_list in grouped.items():
        base_row = {
            "SerialNumber": key[0],
            "Product": key[1],
            "Status": key[2],
            "Warranty Start": key[3],
            "Warranty End": key[4],
        }
        for i, ent in enumerate(ent_list, start=1):
            base_row[f"Entitlement Type {i}"] = ent["Entitlement Type"]
            base_row[f"Entitlement Start {i}"] = ent["Entitlement Start"]
            base_row[f"Entitlement End {i}"] = ent["Entitlement End"]
        final_rows.append(base_row)
    return final_rows


def group_entitlements_horizontally(data):
    grouped = {}
    for entry in data:
        key = (entry['SerialNumber'], entry['Product'], entry['Status'], entry['Warranty Start'], entry['Warranty End'])
        if key not in grouped:
            grouped[key] = []
        grouped[key].append({
            "Entitlement Type": entry.get("Entitlement Type", ""),
            "Entitlement Start": entry.get("Entitlement Start", ""),
            "Entitlement End": entry.get("Entitlement End", "")
        })
    
    final_rows = []
    for key, ent_list in grouped.items():
        base_row = {
            "SerialNumber": key[0],
            "Product": key[1],
            "Status": key[2],
            "Warranty Start": key[3],
            "Warranty End": key[4],
        }
        for i, ent in enumerate(ent_list, start=1):
            base_row[f"Entitlement Type {i}"] = ent["Entitlement Type"]
            base_row[f"Entitlement Start {i}"] = ent["Entitlement Start"]
            base_row[f"Entitlement End {i}"] = ent["Entitlement End"]
        final_rows.append(base_row)
    return final_rows

def save_to_excel(data, out_path):
    df = pd.DataFrame(group_entitlements_horizontally(data))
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
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = max_len + 2
    for cell in ws[1]:
        cell.alignment = Alignment(horizontal="center")
    wb.save(out_path)

if __name__ == "__main__":
    from time import time
    start_time = time()

    os.makedirs(INPUT_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    files = [f for f in os.listdir(INPUT_FOLDER) if f.lower().endswith(('.txt', '.xlsx', '.xls')) and not f.startswith("~$")]
    total_sn_count = 0
    total_success = 0

    for file in files:
        full_path = os.path.join(INPUT_FOLDER, file)
        serials = extract_serials(full_path)
        if not serials:
            continue

        total_sn_count += len(serials)
        print(f"{Fore.CYAN}\n[INFO] Processing file: {file} ({len(serials)} SNs)")
        results = run_parallel_query(serials)
        total_success += len(results)

        out_file = f"Reviewed_{Path(file).stem}_{today_str}.xlsx"
        save_to_excel(results, os.path.join(OUTPUT_FOLDER, out_file))
        print(f"{Fore.GREEN}[OK] Saved output to: {out_file}")

    elapsed = time() - start_time

    print(Fore.YELLOW + "\n" + "=" * 60)
    print(Fore.YELLOW + "FINAL SUMMARY")
    print(Fore.YELLOW + "=" * 60)
    print(Fore.CYAN + f"Files processed        : {len(files)}")
    print(Fore.CYAN + f"Total SNs processed    : {total_sn_count}")
    print(Fore.GREEN + f"Successful SNs returned: {total_success}")
    print(Fore.MAGENTA + f"Output folder          : {OUTPUT_FOLDER}")
    print(Fore.BLUE + f"Time elapsed           : {elapsed:.2f} seconds")
    print("=" * 60 + "\n")
