import time
import pickle
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COOKIE_PATH = os.path.join(SCRIPT_DIR, "cookies.pkl")
HONEYWELL_URL = "https://sps-support.honeywell.com/s/pss/pss-rma/rma-approved"
TEST_SN = "22133B39C6"  # Replace with any SN for testing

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

if __name__ == "__main__":
    options = webdriver.ChromeOptions()
    # Comment out headless to see the browser, keep for silent debug
    # options.add_argument("--headless")
    driver = webdriver.Chrome(options=options)
    driver.get(HONEYWELL_URL)

    # Accept cookie popup
    try:
        accept_btn = WebDriverWait(driver, 6).until(
            EC.element_to_be_clickable((By.XPATH, '//button[contains(text(), "Accept All")]'))
        )
        accept_btn.click()
        print("Accepted cookies.")
    except Exception:
        print("No cookie popup found.")

    # Load cookies and refresh to activate login
    load_cookies(driver, COOKIE_PATH)
    driver.refresh()
    print("Current URL after refresh:", driver.current_url)

    # Try to switch to the correct tab if needed
    try:
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '/html/body/form/div[1]/span[2]/span/div/ul/span[3]/li/a'))
        ).click()
        print("Switched to Check Coverage tab.")
    except Exception:
        print("Could not switch tab or already on correct tab.")

    try:
        # Input SN
        sn_input = WebDriverWait(driver, 12).until(
            EC.presence_of_element_located((By.XPATH, '/html/body/form/div[1]/div/div/span/span[1]/div/div[2]/div/p[2]/input[1]'))
        )
        sn_input.clear()
        sn_input.send_keys(TEST_SN)
        # Click Check Coverage
        check_btn = WebDriverWait(driver, 8).until(
            EC.element_to_be_clickable((By.XPATH, '/html/body/form/div[1]/div/div/span/span[1]/div/div[2]/div/p[2]/input[2]'))
        )
        check_btn.click()
        # Wait for popup
        WebDriverWait(driver, 12).until(
            EC.visibility_of_element_located((By.ID, "AddMaterialToRma"))
        )
        fields = extract_popup_fields(driver)
        print("Extracted fields:")
        for k, v in fields.items():
            print(f"{k}: {v}")

    except Exception as e:
        import traceback
        print("=" * 40)
        print("[ERROR]", str(e))
        try:
            print("Current URL:", driver.current_url)
            print("Title:", driver.title)
            driver.save_screenshot("test_fail.png")
            with open("test_fail.html", "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            print("Saved fail.png and fail.html for debug.")
        except Exception:
            print("Could not dump page info.")
        print(traceback.format_exc())
        print("=" * 40)
    finally:
        # Always try to close the popup if possible
        try:
            cancel_btn = WebDriverWait(driver, 8).until(
                EC.element_to_be_clickable((By.XPATH, '/html/body/form/div[1]/div/div/span/span[2]/div[2]/div/div[4]/a'))
            )
            cancel_btn.click()
            time.sleep(0.4)
        except Exception:
            pass
        driver.quit()
