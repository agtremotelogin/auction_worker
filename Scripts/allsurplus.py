import configparser
import os
import re
import time
import urllib.parse
from datetime import datetime

import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions
from selenium.webdriver.support.ui import WebDriverWait

from filterScripts import filterdataframe, removeSpecialChars, saveImageInFolder

config = configparser.RawConfigParser()
config.read("../conf/expert.properties")
rawdataFloderpath = config.get("GlobalConfig", "expert.global.datafloder.raw.path")
processeddataFloderpath = config.get("GlobalConfig", "expert.global.datafloder.processed.path")
chromeDriverPath = config.get("GlobalConfig", "expert.global.chromedriver.path")


def _parse_auction_date(timer_text: str) -> str:
    """Extract MM/DD/YYYY auction end date from AllSurplus timer text."""
    if "(" in timer_text:
        inner = timer_text.split("(", 1)[1].strip()
        date_str = " ".join(inner.split()[:3]).rstrip(",")
        # Re-normalize 'December 18, 2026' without losing comma between day and year
        match = re.search(r"([A-Za-z]+\s+\d{1,2},\s+\d{4})", inner)
        if match:
            date_str = match.group(1)
        for fmt in ("%B %d, %Y", "%b %d, %Y"):
            try:
                return datetime.strptime(date_str, fmt).strftime("%m/%d/%Y")
            except ValueError:
                continue
    return timer_text.strip()


def allsurplus(keyword, SiteName, negitivePostiveKeyword, lengthOfDataFrame, FinalInsertedCount, FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()

    def GetDetailsOfItem(url: str) -> str:
        driver.get(url)
        time.sleep(3)
        for selector in (".description-table .long-description", ".description-table"):
            els = driver.find_elements(By.CSS_SELECTOR, selector)
            if els and els[0].text.strip():
                return '"' + removeSpecialChars(els[0].text) + '"'
        return "N/A"

    encoded_kw = urllib.parse.quote_plus(keyword.strip())
    data = []
    page = 1
    page_size = 120

    try:
        while True:
            search_url = (
                f"https://www.allsurplus.com/en/search/filters"
                f"?kWord={encoded_kw}&pn={page}&so=&sf=bestfit&ps={page_size}"
            )
            driver.get(search_url)
            time.sleep(5)
            try:
                driver.find_element(By.ID, "btnGDPRAccept").click()
                time.sleep(1)
            except Exception:
                pass

            try:
                WebDriverWait(driver, 20).until(
                    expected_conditions.presence_of_element_located(
                        (By.CSS_SELECTOR, "app-browsesearchresults .row.card-grid > div[id^='asset-']")
                    )
                )
            except Exception:
                break

            cards = driver.find_elements(
                By.CSS_SELECTOR, "app-browsesearchresults .row.card-grid > div[id^='asset-']"
            )
            if not cards:
                break

            for prod in cards:
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", prod)

                raw_id = (prod.get_attribute("id") or "").strip()
                if raw_id.startswith("asset-"):
                    Lot_No = raw_id[len("asset-") :].strip()
                else:
                    Lot_No = prod.find_element(By.CSS_SELECTOR, "span[class='text-uppercase']").find_element(By.XPATH, "..").text.split(":")[1].strip()

                Item_Name = '"' + removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "p.card-title").text) + '"'

                try:
                    Location = prod.find_element(By.CSS_SELECTOR, "p[name='pAssetLocation']").text.strip()
                except Exception:
                    Location = ""

                Auction_Type = "For Auction"
                try:
                    timer_text = prod.find_element(By.CSS_SELECTOR, "app-ux-timer p.timerAttribute").text
                    AuctionDate = _parse_auction_date(timer_text)
                except Exception:
                    AuctionDate = ""

                Auctioneer = "Allsurplus"
                try:
                    Img_URL = prod.find_element(By.CSS_SELECTOR, "a[name='lnkImageAssetDetails'] img").get_attribute("src") or "N/A"
                except Exception:
                    Img_URL = "N/A"

                try:
                    URL = prod.find_element(By.CSS_SELECTOR, "a[name='lnkAssetDetails']").get_attribute("href")
                except Exception:
                    parts = Lot_No.split("-")
                    URL = f"https://www.allsurplus.com/en/asset/{parts[1]}/{parts[0]}" if len(parts) >= 2 else ""

                try:
                    imageName = saveImageInFolder(Img_URL, SiteName, Lot_No)
                except Exception:
                    imageName = "Not available"

                data.append([Lot_No, Item_Name, Location, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL, imageName])

            if len(cards) < page_size:
                break
            page += 1

        if not data:
            return [0, 0, pd.DataFrame()]

        cols = ["Lot_No", "Item_Name", "Location", "Auction_Type", "AuctionDate", "Auctioneer", "URL", "Img_URL", "imageName"]
        datadf = pd.DataFrame(data, columns=cols)
        raw_len = len(datadf)
        datadf.to_csv(os.path.join(rawdataFloderpath, f"allsurplus_{keyword}.csv"), index=False)

        datadf = filterdataframe(datadf, ["Item_Name"], keyword, negitivePostiveKeyword)
        if len(datadf) == 0:
            return [raw_len, 0, pd.DataFrame()]

        datadf = datadf.copy()
        datadf["Description"] = datadf["URL"].apply(GetDetailsOfItem)
        datadf = datadf[["Lot_No", "Item_Name", "Description", "Location", "Auction_Type", "AuctionDate", "Auctioneer", "URL", "Img_URL", "imageName"]]
        datadf.to_csv(os.path.join(processeddataFloderpath, f"allsurplus_{keyword}.csv"), index=False)
        return [raw_len, len(datadf), datadf]
    finally:
        try:
            driver.quit()
        except Exception:
            pass
