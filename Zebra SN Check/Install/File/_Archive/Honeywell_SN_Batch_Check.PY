import time
import pickle
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from concurrent.futures import ProcessPoolExecutor

SN_INPUT_PATH = r"C:\Zebra SN Check\SN_To_Be_Check\Honeywell_SN_Check.txt"
OUTPUT_PATH = r"C:\Zebra SN Check\SN_Checked\honeywell_coverage_results.xlsx"
COOKIE_PATH = r"C:\Zebra SN Check\Install\File\cookies.pkl"
HONEYWELL_URL = "https://sps-support.honeywell.com/s/pss/pss-rma/rma-approved"
GROUP_SIZE = 10

# Load serial numbers
with open(SN_INPUT_PATH, "r", encoding="utf-8") as f:
    sn_list = [line.strip() for line in f if line.strip()]

def load_cookies(driver, cookie_path):
    with open(cookie_path, "rb") as f:
        cookies = pickle.load(f)
    for cookie in cookies:
        # Fix domain for Honeywell site
        if "sameSite" in cookie:
            del cookie["sameSite"]
        driver.add_cookie(cookie)

def process_sn_group(sn_group):
    options = webdriver.ChromeOptions()
    driver = webdriver.Chrome(options=options)
    driver.get(HONEYWELL_URL)

    # --- Handle cookie popup ---
    try:
        accept_btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, '//button[contains(text(), "Accept All")]'))
        )
        accept_btn.click()
        time.sleep(0.5)
        print("Accepted cookies.")
    except Exception:
        print("No cookie popup found.")

    # Load cookies for login
    load_cookies(driver, COOKIE_PATH)
    driver.refresh()  # Must refresh to enter login session

    results = []
    for sn in sn_group:
        try:
            sn_input = WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.ID, "j_id0:j_id1:enteredSlNo"))
            )
            sn_input.clear()
            sn_input.send_keys(sn)
            WebDriverWait(driver, 8).until(
                EC.element_to_be_clickable((By.ID, "j_id0:j_id1:addSLbt"))
            ).click()
            WebDriverWait(driver, 12).until(
                EC.visibility_of_element_located((By.ID, "AddMaterialToRma"))
            )
            def get_text_safe(by, value):
                try:
                    return driver.find_element(by, value).text.strip()
                except Exception:
                    return ""
            result = {
                "SerialNumber": sn,
                "MaterialNumber": get_text_safe(By.XPATH, '//span[@id="j_id0:j_id1:j_id704"]//p[contains(text(),"Material Number:")]/following-sibling::p'),
                "MaterialDescription": get_text_safe(By.XPATH, '//span[@id="j_id0:j_id1:j_id704"]//p[contains(text(),"Material Description:")]/following-sibling::p'),
                "RepairEntitlement": get_text_safe(By.XPATH, '//div[@id="AddMatRmaDetails2"]//p[contains(text(),"Repair Entitlement:")]/following-sibling::p'),
                "WarrantyEndDate": get_text_safe(By.XPATH, '//div[@id="AddMatRmaDetails2"]//p[contains(text(),"Warranty End Date:")]/following-sibling::p/span'),
                "ContractNumber": get_text_safe(By.XPATH, '//div[@id="AddMatRmaDetails2"]//p[contains(text(),"Contract Number:")]/following-sibling::p/span'),
                "ContractEndDate": get_text_safe(By.XPATH, '//div[@id="AddMatRmaDetails2"]//p[contains(text(),"Contract End Date:")]/following-sibling::p/span')
            }
        except Exception as e:
            result = {"SerialNumber": sn, "Error": str(e)}

        results.append(result)
        # Auto-close popup
        try:
            cancel_btn = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.ID, "j_id0:j_id1:j_id737"))
            )
            cancel_btn.click()
            WebDriverWait(driver, 8).until(
                EC.element_to_be_clickable((By.ID, "j_id0:j_id1:enteredSlNo"))
            )
        except Exception:
            pass
        time.sleep(0.5)
    driver.quit()
    return results


def chunk_list(lst, n):
    return [lst[i:i+n] for i in range(0, len(lst), n)]

if __name__ == "__main__":
    groups = chunk_list(sn_list, GROUP_SIZE)
    all_results = []
    with ProcessPoolExecutor() as executor:
        futures = [executor.submit(process_sn_group, group) for group in groups]
        for f in futures:
            all_results.extend(f.result())
    pd.DataFrame(all_results).to_excel(OUTPUT_PATH, index=False)
    print(f"Done. Results saved to {OUTPUT_PATH}")
