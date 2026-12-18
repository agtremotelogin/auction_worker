import os
import time
import sys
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
def rowellauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(5)        
                    
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='content ins_cnt description-info-content']").text)+"\""
            print(Description)
        except:
            Description='N/A'
        
        driver.find_element(By.CSS_SELECTOR,"a[class='aucinfo']").click()
        time.sleep(7)        
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"p[class='mb-0 handCursor']").text
            print(Location)
        except:
            Location=""        
        try:
            AuctionDate = driver.find_element(By.CSS_SELECTOR,"p[class='mb-1 catalog-date-time']").text
            print(AuctionDate)
        except:
            AuctionDate = ""        		
                    
        return pd.Series([AuctionDate,Location,Description])
    driver.get("https://www.rowellauctions.com/search/lots/all-sales/ending-soon/all-categories/all-locations?terms=")
    time.sleep(15)
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"p[class='small mb-1']").text.split()[0])
    loopNoOfTime=int(totalNoOfItemsOnSite/50)+1
    data=[]
    for lo in range(loopNoOfTime):        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='card lot-tile  ']"):
            Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='card-img-top']").find_element(By.TAG_NAME, 'img').get_attribute('src')
            print(Img_URL)
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='card-body']").find_element(By.TAG_NAME, 'a').get_attribute('href'))
            Lot_No=URL.split('lot/')[1].split('?')[0]    
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='card-body']").find_element(By.TAG_NAME, 'h3').text)+"\""
            Auction_Type="For Auction"
            Auctioneer="rowellauctions"
            if URL !='Available':
                data.append([Lot_No,Img_URL,URL,Item_Name,Auction_Type,Auctioneer])
            else:
                pass            
        try:
            driver.get("https://www.rowellauctions.com/search/lots/all-sales/ending-soon/all-categories/all-locations?terms=&page="+str(lo+2))
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Img_URL','URL','Item_Name','Auction_Type','Auctioneer'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Img_URL','URL','Item_Name','Auction_Type','Auctioneer'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['AuctionDate','Location','Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    