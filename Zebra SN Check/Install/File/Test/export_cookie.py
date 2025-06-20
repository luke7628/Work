from selenium import webdriver
import pickle
import time
import os

HONEYWELL_URL = "https://sps-support.honeywell.com/s/pss/pss-rma/rma-approved"

# Automatically save cookies.pkl in the same folder as this script
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COOKIE_PATH = os.path.join(SCRIPT_DIR, "cookies.pkl")

driver = webdriver.Chrome()
driver.get(HONEYWELL_URL)
print("Please log in manually in the browser. After login is complete and you see the normal coverage page, press Enter here to save cookies.")
input("Press Enter to export login cookies...")

with open(COOKIE_PATH, "wb") as f:
    pickle.dump(driver.get_cookies(), f)
print(f"Cookies exported to {COOKIE_PATH}")

driver.quit()
