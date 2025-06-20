import time
import pickle
import pandas as pd
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from concurrent.futures import ProcessPoolExecutor

SN_INPUT_PATH = r"C:\Zebra SN Check\SN_To_Be_Check\Honeywell_SN_Check.txt"
OUTPUT_PATH = r"C:\Zebra SN Check\SN_Checked\honeywell_coverage_results.xlsx"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COOKIE_PATH = os.path.join(SCRIPT_DIR, "cookies.pkl")
HONEYWELL_URL = "https://sps-support.honeywell.com/s/pss/pss-rma/rma-approved"
GROUP_SIZE = 10

def check_cookie_valid():
    return os.path.exists(COOKIE_PATH) and os.path.getsize(COOKIE_PATH) > 100

def save_cookies_from_login():
    driver = webdriver.Chrome()
    driver.get(HONEYWELL_URL)
    # Accept cookie popup if exists
    try:
        accept_btn = WebDriverWait(driver, 6).until(
            EC.element_to_be_clickable((By.XPATH, '//button[contains(text(), "Accept All")]'))
        )
        accept_btn.click()
        print("Accepted cookies.")
    except Exception:
        print("No cookie popup found.")
    print("Please log in manually in the browser window.")
    input("When you finish login (and see the main Honeywell RMA page), press Enter to save cookies and continue...")
    with open(COOKIE_PATH, "wb") as f:
        pickle.dump(driver.get_cookies(), f)
    print(f"Cookies exported to {COOKIE_PATH}")
    driver.quit()

def load_cookies(driver, cookie_path):
    with open(cookie_path, "rb") as f:
        cookies = pickle.load(f)
    for cookie in cookies:
        if "sameSite" in cookie:
            del cookie["sameSite"]
        try:
            driver.add_cookie(cookie)
        except Exception:
            pass

def extract_popup_fields(driver):
    def get_popup_text(xpath):
        try:
            return driver.find_element(By.XPATH, xpath).text.strip()
        except Exception:
            return ""
    return {
        "SerialNumber": get_popup_text('//*[@id="AddMatRmaDetails1"]/div/p[2]'),
        "MaterialNumber": get_popup_text('//*[@id="j_id0:j_id1:j_id704"]/div[1]/p[2]'),
        "MaterialDescription": get_popup_text('//*[@id="j_id0:j_id1:j_id704"]/div[2]/p[2]'),
        "RepairEntitlement": get_popup_text('//*[@id="AddMatRmaDetails2"]/div[1]/p[2]'),
        "WarrantyEndDate": get_popup_text('//*[@id="AddMatRmaDetails2"]/div[2]/p[2]/span'),
        "ContractNumber": get_popup_text('//*[@id="AddMatRmaDetails2"]/div[3]/p[2]/span'),
        "ContractEndDate": get_popup_text('//*[@id="AddMatRmaDetails2"]/div[4]/p[2]/span')
    }

def process_sn_group(sn_group):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    driver = webdriver.Chrome(options=options)
    driver.get(HONEYWELL_URL)
    # Accept cookie popup if it appears
    try:
        accept_btn = WebDriverWait(driver, 6).until(
            EC.element_to_be_clickable((By.XPATH, '//button[contains(text(), "Accept All")]'))
        )
        accept_btn.click()
    except Exception:
        pass

    # Load login cookies
    load_cookies(driver, COOKIE_PATH)
    driver.refresh()

    # Switch to Check Coverage tab (by href or tab id)
    try:
        tab = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//a[contains(@href, "/RMA_CheckCoverage")]'))
        )
        tab.click()
        time.sleep(1)
    except Exception:
        pass

    results = []
    for sn in sn_group:
        try:
            # Input SN
            sn_input = WebDriverWait(driver, 12).until(
                EC.presence_of_element_located((By.ID, "j_id0:j_id1:enteredSlNo"))
            )
            sn_input.clear()
            sn_input.send_keys(sn)

            # Click Check Coverage
            check_btn = WebDriverWait(driver, 8).until(
                EC.element_to_be_clickable((By.ID, "j_id0:j_id1:addSLbt"))
            )
            check_btn.click()

            # Wait for popup
            WebDriverWait(driver, 12).until(
                EC.visibility_of_element_located((By.ID, "AddMaterialToRma"))
            )
            fields = extract_popup_fields(driver)
            fields["SerialNumber_Queried"] = sn
            results.append(fields)
        except Exception as e:
            results.append({
                "SerialNumber_Queried": sn,
                "Error": str(e)
            })
        # Close the popup using close icon
        try:
            close_btn = WebDriverWait(driver, 8).until(
                EC.element_to_be_clickable((By.ID, "addMaterialCloseIcon"))
            )
            close_btn.click()
            time.sleep(0.4)
        except Exception:
            pass
        time.sleep(0.3)
    driver.quit()
    return results

def chunk_list(lst, n):
    return [lst[i:i + n] for i in range(0, len(lst), n)]

if __name__ == "__main__":
    if not check_cookie_valid():
        print("[INFO] Cookie not found or expired. Manual login is required.")
        save_cookies_from_login()
    else:
        print("[INFO] Cookie found. Using headless mode.")

    with open(SN_INPUT_PATH, "r", encoding="utf-8") as f:
        sn_list = [line.strip() for line in f if line.strip()]

    groups = chunk_list(sn_list, GROUP_SIZE)
    all_results = []
    with ProcessPoolExecutor() as executor:
        futures = [executor.submit(process_sn_group, group) for group in groups]
        for f in futures:
            all_results.extend(f.result())
    pd.DataFrame(all_results).to_excel(OUTPUT_PATH, index=False)
    print(f"Done. Results saved to {OUTPUT_PATH}")
