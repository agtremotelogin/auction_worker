import os
import time
from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import pandas as pd
import time
import re
from selenium.webdriver.common.action_chains import ActionChains
import numpy as np
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from datetime import datetime
import glob
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
options = Options()
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from path import Path
import logging
import os
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def purplewave(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        WebDriverWait(driver, 30).until(expected_conditions.presence_of_element_located((By.ID, "item-details")))
        return "\""+removeSpecialChars(driver.find_element(By.ID,"item-details").text)+"\""
    driver.get("https://www.purplewave.com/search")
    time.sleep(5)    
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[class='col-md-12 matches-found']").text.split()[0][1:])   
    loopNoOfTime=int(totalNoOfItemsOnSite/50)+1
    data=[]
    print(loopNoOfTime)
    for lo in range(loopNoOfTime):
        for prod in  driver.find_elements(By.CSS_SELECTOR,"div[class='row record_list']"):
            Lot_No=prod.find_element(By.CSS_SELECTOR,"a[class='item-number']").text
            Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='img-responsive']").get_attribute('src')
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[data-action='viewitem']").get_attribute('href'))
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='first-line col-xs-12']").text)+"\""
            try:
                Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class=' item-company']").text
            except:
                Auctioneer='Not Available'
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"div[class='item-location']").text
            except:
                Location='Not Available'                
            try:
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[class='countdown_state']").text
            except:
                AuctionDate='Not Available'
            Auction_Type='For Auction'
            if URL !='Available':
                data.append([Lot_No, Item_Name, Location, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL])
            else:
                pass             
        try:
            driver.find_element(By.XPATH,"//a[contains(text(), ' Next')]").click()
            time.sleep(2)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No', 'Item_Name', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf['Description'] = datadf.apply(lambda row:GetDetailsOfItem(row['URL']) , axis = 1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 