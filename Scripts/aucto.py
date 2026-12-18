import os
import time
import sys
from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import pandas as pd
from datetime import date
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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder

def aucto(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()  
    driver.get("https://www.aucto.com/events")    
    time.sleep(10)
    time.sleep(10)     
    driver.find_element(By.ID,"rc_select_2").send_keys(keyword,Keys.ENTER)    
    time.sleep(5)
    loops=''
    try:
        totalItems=int(driver.find_element(By.CSS_SELECTOR,"li[class='ant-pagination-total-text']").text.split('of ')[1].split()[0].strip())
        print(totalItems)
        loops=int(totalItems/24)+1    
    except:
        loops=0
    print(loops)
    data=[]    
    for lo in range(loops):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='sc-241f5fd3-0 jWiVWH event-lot-card sc-4b9d35d3-0 jjKOzT MuiBox-root css-j7qwjs']"):
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='sc-d0978bc-0 bSmZNj ant-tooltip-open']").text)+"\""
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='MuiBox-root css-0']").find_element(By.TAG_NAME,'a').get_attribute('href')            
            try:
                today_date = date.today()
                days=int(prod.find_element(By.CSS_SELECTOR,"div[class='event-lot-card-timer__day MuiBox-root css-0']").text.strip())
                print(days)
                AuctionDate = today_date + timedelta(days)
                print(AuctionDate)
            except:
                try:
                    AuctionDate=prod.find_element(By.CSS_SELECTOR,"div[class='address-21 valign-text-bottom roboto-normal-alabaster-14px lot-remaining-time']").text
                    print(AuctionDate)
                except:
                    AuctionDate=''
            try:                    
                Auctioneer=prod.find_element(By.CSS_SELECTOR,"p[class='MuiTypography-root MuiTypography-body1 css-1qjmhca']").text.strip()
            except:
                Auctioneer='aucto'
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"p[class='MuiTypography-root MuiTypography-body1 css-1dao5vk']").text.strip()
                print(Location)
            except:
                Location=''            
            Lot_No=URL[-7:]
            print(Lot_No)
            Auction_Type='For Auction'
            Description=Item_Name
            try:            
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='event-lot-card__image MuiBox-root css-0']").get_attribute('style').split('url(')[1].split(')')[0]  
                print(Img_URL)
            except:
                Img_URL=''
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'           
            data.append([Item_Name,URL,AuctionDate,Auctioneer,Location,Lot_No,Auction_Type,Description,Img_URL,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"a[aria-label='Next']").click()
        except:
            pass
    if len(data)==0:
        driver.close()
    else:			
        datadf=pd.DataFrame(data,columns=['Item_Name','URL','AuctionDate','Auctioneer','Location','Lot_No','Auction_Type','Description','Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','URL','AuctionDate','Auctioneer','Location','Lot_No','Auction_Type','Description','Img_URL','imageName'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'aucto_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:            
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'aucto_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]   