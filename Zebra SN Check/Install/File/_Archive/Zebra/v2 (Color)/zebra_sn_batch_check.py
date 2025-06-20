import os
import pandas as pd
import requests
import json
from datetime import datetime
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.table import Table, TableStyleInfo
from concurrent.futures import ThreadPoolExecutor, as_completed
from colorama import init, Fore
from tqdm import tqdm
import urllib3
import time
import multiprocessing
from traceback import format_exc

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
init(autoreset=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FOLDER = os.path.join(BASE_DIR, "SN_to_be_check")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "SN_Checked")
RETRY_COUNT = 3

cpu_count = multiprocessing.cpu_count()
recommended_threads = cpu_count * 2 if cpu_count <= 16 else int(cpu_count * 1.5)
MAX_WORKERS = recommended_threads

today_str = datetime.now().strftime("%Y-%m-%d")
print(f"{Fore.CYAN}Detected {cpu_count} CPU cores. Recommended threads: {MAX_WORKERS}")

def is_valid_sn(sn):
    sn_upper = sn.strip().upper()
    return sn_upper not in ["", "HIDDEN", "N/A"] and "VM3" not in sn_upper

def extract_serials(file_path):
    try:
        if file_path.lower().endswith(".xlsx"):
            assets_df = pd.read_excel(file_path, sheet_name="Assets", usecols="D", skiprows=1, engine='openpyxl')
            pm_df = pd.read_excel(file_path, sheet_name="PM", usecols="D", skiprows=1, engine='openpyxl')
            combined = pd.concat([assets_df, pm_df], ignore_index=True)
            serials = combined.dropna().astype(str).apply(lambda x: x.strip().upper())
        elif file_path.lower().endswith(".txt"):
            with open(file_path, 'r') as f:
                serials = pd.Series([line.strip().upper() for line in f if line.strip()])
        else:
            return []
        valid_serials = [sn for sn in serials if is_valid_sn(sn)]
        return list(pd.Series(valid_serials).drop_duplicates().tolist())
    except:
        return []

def query_sn(sn):
    url = "https://supportcommunity.zebra.com:443/s/sfsites/aura?r=3&other.RMAR2_Aura_CaseExtract_CCOM.serialCalloutEVM=1"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "*/*",
        "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
        "Origin": "https://supportcommunity.zebra.com",
        "Referer": "https://supportcommunity.zebra.com/s/warrantycheck?language=en_US",
        "Connection": "close"
    }
    cookies = {
        "renderCtx": "...",
        "guest_uuid_essential_0DMi0000000Chop": "..."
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
            r = requests.post(url, headers=headers, cookies=cookies, data=data, verify=False, timeout=10)
            resp = r.json()
            actions = resp.get("actions", [])
            if not actions or "returnValue" not in actions[0]:
                return {"SerialNumber": sn, "Status": "INVALID STRUCTURE", "ErrorDetails": "Missing returnValue"}
            assets = actions[0]["returnValue"].get("ListOfZEBSerialNumber", {}).get("Asset", [])
            if not assets:
                return {"SerialNumber": sn, "Status": "NOT FOUND", "ErrorDetails": ""}
            results = []
            for asset in assets:
                serial = asset.get("SerialNumber", sn)
                product = asset.get("Product", "")
                status = asset.get("Status", "")
                start = asset.get("WarrantyStartDate", "")
                end = asset.get("WarrantyEndDate", "")
                entitlements = asset.get("ListOfServiceDetails", {}).get("ServiceDetails", [])
                if not entitlements:
                    results.append({
                        "SerialNumber": serial, "Status": status, "Product": product,
                        "Warranty Start": start, "Warranty End": end,
                        "Entitlement Type": "", "Entitlement Start": "", "Entitlement End": "", "ErrorDetails": ""
                    })
                else:
                    for ent in entitlements:
                        results.append({
                            "SerialNumber": serial, "Status": status, "Product": product,
                            "Warranty Start": start, "Warranty End": end,
                            "Entitlement Type": ent.get("Type_x", ""),
                            "Entitlement Start": ent.get("EntitlementStartDate", ""),
                            "Entitlement End": ent.get("EntitlementEndDate", ""),
                            "ErrorDetails": ""
                        })
            return results
        except:
            if attempt == RETRY_COUNT - 1:
                return {"SerialNumber": sn, "Status": "ERROR", "ErrorDetails": format_exc()}
            time.sleep(1)

def run_parallel_query(sn_list):
    results = []
    success_count = 0
    error_count = 0
    invalid_count = 0
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(query_sn, sn): sn for sn in sn_list}
        for future in tqdm(as_completed(futures), total=len(futures), desc="Checking SNs", ncols=100, unit="SN"):
            res = future.result()
            if isinstance(res, list):
                results.extend(res)
                success_count += 1
            elif res.get("Status") == "ERROR":
                results.append(res)
                error_count += 1
            else:
                results.append(res)
                invalid_count += 1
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

def apply_table_style(ws):
    end_col = ws.max_column
    end_row = ws.max_row
    table_ref = f"A1:{chr(64 + end_col)}{end_row}"
    table = Table(displayName="ZebraData", ref=table_ref)
    style = TableStyleInfo(name="TableStyleMedium9", showRowStripes=True)
    table.tableStyleInfo = style
    ws.add_table(table)

def save_results_to_excel(results, output_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Results"
    df = pd.DataFrame(results)
    for r in dataframe_to_rows(df, index=False, header=True):
        ws.append(r)
    auto_adjust_column_width(ws)
    apply_table_style(ws)
    wb.save(output_path)

def process_file(file):
    full_path = os.path.join(INPUT_FOLDER, file)
    serials = extract_serials(full_path)
    if not serials:
        print(f"{Fore.YELLOW}[Skipped] No valid SNs found in {file}")
        return
    print(f"{Fore.CYAN}\nProcessing {file} with {len(serials)} SNs...")
    results = run_parallel_query(serials)
    reviewed_name = f"Reviewed {os.path.splitext(file)[0]} {today_str}.xlsx"
    output_path = os.path.join(OUTPUT_FOLDER, reviewed_name)
    save_results_to_excel(results, output_path)
    print(f"{Fore.GREEN}Saved to: {output_path}\n")

def main():
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    if not os.path.exists(INPUT_FOLDER):
        print(f"{Fore.RED}[ERROR] Input folder not found: {INPUT_FOLDER}")
        return
    files = [f for f in os.listdir(INPUT_FOLDER) if f.lower().endswith(('.xlsx', '.txt')) and not f.startswith("~$")]
    if not files:
        print(f"{Fore.YELLOW}No input files found.")
        return
    for file in files:
        process_file(file)

if __name__ == "__main__":
    main()
