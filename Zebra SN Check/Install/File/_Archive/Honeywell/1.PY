import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Config
SN_INPUT_PATH = r"C:\Zebra SN Check\SN_To_Be_Check\Honeywell_SN_Check.txt"  # TXT file, one SN per line
OUTPUT_PATH = r"C:\Zebra SN Check\SN_Checked\honeywell_coverage_results.xlsx"
HONEYWELL_URL = "https://sps-support.honeywell.com/s/pss/pss-rma/rma-approved"

# Load serial numbers from txt file
with open(SN_INPUT_PATH, "r", encoding="utf-8") as f:
    sn_list = [line.strip() for line in f if line.strip()]

# Start Chrome
options = webdriver.ChromeOptions()
# options.add_argument("--headless") # (Optional) run Chrome in headless mode
driver = webdriver.Chrome(options=options)

driver.get(HONEYWELL_URL)
print("Please log in to Honeywell manually, then press Enter here to continue...")
input("After login is complete, press Enter to start batch checking.")

results = []

for idx, sn in enumerate(sn_list, 1):
    print(f"Checking {idx}/{len(sn_list)}: {sn} ...")
    try:
        # Find and fill the Serial Number field (adjust the selector as needed)
        sn_input = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, '//input[@placeholder="Serial Number"]'))
        )
        sn_input.clear()
        sn_input.send_keys(sn)
        time.sleep(0.3)

        # Click the "Check Coverage" button
        check_btn = driver.find_element(By.XPATH, '//button[contains(text(), "Check Coverage")]')
        check_btn.click()

        # Wait for the result to appear (customize this XPATH for your result area)
        result_elem = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.XPATH, '//div[contains(@class,"coverageResult") or contains(text(),"Coverage") or @id="your_result_id"]'))
        )
        coverage = result_elem.text.strip()
    except Exception as e:
        coverage = f"ERROR: {str(e)}"
    results.append({"SerialNumber": sn, "Coverage": coverage})

    # Optional: Avoid being rate-limited
    time.sleep(1.5)

# Save results to Excel
pd.DataFrame(results).to_excel(OUTPUT_PATH, index=False)
print(f"Done. Results saved to {OUTPUT_PATH}")
driver.quit()
input("Press Enter to exit.")
