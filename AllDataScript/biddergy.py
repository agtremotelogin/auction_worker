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
def biddergy(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)        
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='auction-description']").text)+"\""
            print(Description)
        except:
            Description=''
        try:
            Location=driver.find_elements("p[class='title-display']")[0].text
            print(Location)
        except:
            Location='N/A'                        
        return pd.Series([Description,Location])      
        
    driver.get("https://www.biddergy.com/Browse?CategoryID=9&StatusFilter=active_only&ListingTimeOrigin=ending&ListingTimeHours=168")
    time.sleep(10)    
    try:            
        loopNoOfTime=int(driver.find_element(By.XPATH, "//ul[@class='pagination']/li[last()-1]/a").text.strip())        
    except:
        totalNoOfItemsOnSite=0
        loopNoOfTime=0        
    print("loopNoOfTime",loopNoOfTime)
    data=[]    
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements(By.CSS_SELECTOR,"section[class='listing-row']"):
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h1[class='title inlinebidding']").find_element(By.TAG_NAME,'a').text)+"\""
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"h1[class='title inlinebidding']").find_element(By.TAG_NAME,'a').get_attribute('href'))
            Lot_No=prod.find_element(By.CSS_SELECTOR,"h1[class='title inlinebidding']").find_element(By.TAG_NAME,'a').text.split('-')[0].split()[1].strip()            
            AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[data-epoch='starting']").text        
            
            print(AuctionDate)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='col-xs-12 col-sm-3 col-lg-2 img-container']").find_element(By.TAG_NAME,'img').get_attribute('src')
            except:
                Img_URL='N/A'            
            Auction_Type="For Auction"
            Auctioneer="biddergy"
            if URL !='Available':  
                data.append([Item_Name,URL,Lot_No,AuctionDate,Auction_Type,Auctioneer,Img_URL])
            else:
                pass            
        try:
            driver.find_element(By.XPATH,"//ul[@class='pagination']/li[last()]/a").click()
            time.sleep(5)
        except:
            pass                
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','URL','Lot_No','AuctionDate','Auction_Type','Auctioneer','Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','URL','Lot_No','AuctionDate','Auction_Type','Auctioneer','Img_URL'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','Location']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
        
        

    