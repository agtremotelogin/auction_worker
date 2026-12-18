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
def ironboundauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)        		
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='content ins_cnt description-info-content']").text)+"\""
            print(Description)
        except:
            Description=''        			
        driver.find_element(By.CSS_SELECTOR,"a[class='aucinfo']").click()
        time.sleep(2)        
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"span[class='sale-date']").text.strip()
            print(AuctionDate)
        except:
            AuctionDate=''	                
                               
        return pd.Series([AuctionDate,Description])		
    driver.get('https://bid.ironboundauctions.com/search?page=1&view=grid&catm=any&order=timeleft&live=yes&hybrid=yes&timed=yes&regular=yes&buynow=yes&makeoffer=yes&xclosed=yes&featured=no')
    time.sleep(10)       
    try:
        loops=int(driver.find_elements(By.XPATH,"//span[@class='paginator']/span[@class='selected']")[0].text)
    except:
        loops=0   
    print(loops)            
    data=[]    
    for lo in range(loops):        
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"li[class='item-block ']"):            
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"a[class='yaaa']").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.TAG_NAME,"figure").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='yaaa']").get_attribute('href'))
            print(URL)
            Auctioneer='ironboundauctions'
            Auction_Type = 'For Auction'
            try:
                Lot_No=prod.find_element(By.CSS_SELECTOR,"div[class='bdttle']").find_element(By.TAG_NAME,'i').find_element(By.TAG_NAME,'a').text[5:]
                print(Lot_No)
            except:
                Lot_No=	''
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"span[class='sale_name']").text.strip()
                print(Location)
            except:
                Location=''
            if URL !='Available':                
                data.append([Item_Name,Auctioneer,Auction_Type,Img_URL,URL,Lot_No,Location])
            else:
                pass            
        try:            
            driver.find_element(By.LINK_TEXT,str(lo+2)).click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','Img_URL','URL','Lot_No','Location'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','Img_URL','URL','Lot_No','Location'])        
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 		