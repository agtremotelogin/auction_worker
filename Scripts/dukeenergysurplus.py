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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def dukeenergysurplus(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):   
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(url):
        driver.get(url)
        time.sleep(2)        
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
            Location=driver.find_element(By.CSS_SELECTOR,"h4[class='detail__subtitle']").text.split('in')[1].strip()
            print(Location)
        except: 
            Location="Various Locations, FL US"
                           
        return pd.Series([Description,AuctionDate,Location])
    
    
    driver.get("https://dukeenergysurplus.com/")
    time.sleep(5) 
    driver.find_element(By.CSS_SELECTOR,"input[id='FullTextQuery1']").send_keys(keyword) 
    time.sleep(1) 
    driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-default btn-sm']").click()
    time.sleep(5) 
    try:    
        loops=int(driver.find_element(By.XPATH,"//ul[@class='pagination']/li[last()-1]/a").text.strip())
    except:
        if driver.find_elements(By.CSS_SELECTOR,"div[class^='panel panel-default clearfix listing']"):            
            loops=1
        else:            
            loops=0 
    print(loops)            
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
                URL=prod.find_element(By.CSS_SELECTOR,"h1[class='title']").find_element(By.TAG_NAME,"a").get_attribute('href')
                print(URL)
            except:
                URL=''
            try:                
                Auctioneer=prod.find_element(By.CSS_SELECTOR,"span[class='seller']").find_element(By.TAG_NAME,"a").text
                print(Auctioneer)
            except:
                try:
                    Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='seller']").find_element(By.TAG_NAME,"a").text
                    print(Auctioneer)
                except:
                    Auctioneer="dukeenergysurplus"
            Auction_Type = 'For Auction'
            Lot_No=URL.split('Details/')[1].split('/')[0]
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([URL,Img_URL,Item_Name,Auction_Type,Auctioneer,Lot_No,imageName])
        try:
            driver.find_element(By.XPATH,"//ul[@class='pagination']/li[last()]/a").click()
            time.sleep(10)
        except:
            pass            
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['URL','Img_URL','Item_Name','Auction_Type','Auctioneer','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['URL','Img_URL','Item_Name','Auction_Type','Auctioneer','Lot_No','imageName'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'dukeenergysurplus_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf
            datadf.to_csv(os.path.join(processeddataFloderpath,'dukeenergysurplus_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 