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
def mesauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(url):
        driver.get(url)
        time.sleep(2)
        try:
            Lot_No=driver.find_element(By.XPATH,"//strong[contains(text(),'Item')]").text.split('#')[1].strip()
            print(Lot_No)
        except: 
            Lot_No="N/A"
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='panel-body description']").text)+"\""
            print(Description)
        except: 
            Description="N/A"
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"span[class='awe-rt-endingDTTM']").text
        except: 
            AuctionDate="00/00/0000"
          
        print(AuctionDate)        
               
        try:
            Location=driver.find_element(By.XPATH,"//div[@class='detail__user-summary']/text()[2]").text.strip()
            print(Location)
        except: 
            Location="USA"
                           
        return pd.Series([Lot_No,Description,AuctionDate,Location])
    
    
    driver.get("https://mesauctions.com/Browse?CategoryID=9&StatusFilter=active_only&ListingTimeHours=168")
    time.sleep(5)    
    try:    
        loops=int(driver.find_element(By.XPATH,"//ul[@class='pagination']/li[last()-1]/a").text.strip())
    except:
        loops=0  
    data=[]    
    for lo in range(loops):        
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class^='panel panel-default clearfix listing']"):            
            try:
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h1[class='title']").find_element(By.TAG_NAME,"a").text)+"\""
                print(Item_Name)
            except:
                Item_Name=''
            try:    
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='col-xs-4 col-sm-3 col-lg-2 img-container']").find_element(By.TAG_NAME,"img").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL=''
            try:              
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"h1[class='title']").find_element(By.TAG_NAME,"a").get_attribute('href'))
                print(URL)
            except:
                URL=''
            try:                
                Auctioneer=prod.find_element(By.CSS_SELECTOR,"h2[class='subtitle']").find_element(By.TAG_NAME,"a").text
                print(Auctioneer)
            except:
                try:
                    Auctioneer=prod.find_element(By.CSS_SELECTOR,"h2[class='subtitle']").text
                    print(Auctioneer)
                except:
                    Auctioneer="mesauctions"
            Auction_Type = 'For Auction'
            if URL !='Available': 
                data.append([URL,Img_URL,Item_Name,Auction_Type,Auctioneer])
            else:
                pass            
        try:
            driver.find_element(By.XPATH,"//ul[@class='pagination']/li[last()]/a").click()
            time.sleep(10)
        except:
            pass            
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['URL','Img_URL','Item_Name','Auction_Type','Auctioneer'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['URL','Img_URL','Item_Name','Auction_Type','Auctioneer'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'mesauctions_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Lot_No','Description','AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 