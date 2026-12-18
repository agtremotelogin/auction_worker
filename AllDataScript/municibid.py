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
from datetime import timedelta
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
def municibid(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No=driver.find_element(By.CSS_SELECTOR,"div[class='col-12 page-title-item']").find_element(By.TAG_NAME,'h2').text.split('|')[0].split(':')[1].strip()
        except:
            Lot_No='N/A'
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"span[class='awe-rt-endingDTTM']").text
        except:
            AuctionDate='N/A'
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.XPATH,"//h1[contains(text(), 'Item Description')]").find_element(By.XPATH,'..').text)+"\""
        except:
            Description='N/A' 
        return pd.Series([Lot_No,AuctionDate,Description]) 
    driver.get("https://municibid.com/Browse?CategoryID=9&ListingTimeOrigin=ending&ListingTimeHours=168&StatusFilter=active_only")
    time.sleep(10)    
    try:            
        loopNoOfTime=int(driver.find_elements(By.XPATH, "//ul[@class='pagination']/li[last()-1]/a")[0].text.strip())              
    except:
        loopNoOfTime=0
        
    print("loopNoOfTime",loopNoOfTime)
    data=[]    
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class^='row browse-item']"):
            Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='col-md-3 browse-image d-none d-md-block']").find_element(By.TAG_NAME,'img').get_attribute('src')
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='col-md-3 browse-image d-none d-md-block']").find_element(By.TAG_NAME,'a').get_attribute('href'))
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h1[class='text-truncate']").text)+"\""
            Location,Auc=prod.find_element(By.CSS_SELECTOR,"div[class='row h-100 align-items-center']").find_element(By.TAG_NAME,'h2').text.split('|')
            Auction_Type='For Auction'
            Auctioneer = Auc.strip()
            print(Location)
            print(Auctioneer)
            if URL !='Available': 
                data.append([Img_URL,URL,Item_Name,Location,Auctioneer,Auction_Type])
            else:
                pass             
        try:
            driver.find_elements(By.XPATH,"//ul[@class='pagination']/li[last()]/a")[0].click()
            time.sleep(5)
        except:
            pass                 
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Location','Auctioneer','Auction_Type'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Location','Auctioneer','Auction_Type'])       
        if len(datadf)==0:
            driver.close()
        else:				
            datadf[['Lot_No','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]