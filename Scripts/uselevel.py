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
def uselevel(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()        
    driver.get("https://www.uselevel.com/auctions/search")
    time.sleep(10) 
    time.sleep(10) 
    driver.find_element(By.CSS_SELECTOR,"input[name='keywords']").send_keys(keyword) 
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"button[type='submit']").click() 
    time.sleep(10)        
    data=[]
    try:
        totalnoofitems=int(driver.find_element(By.CSS_SELECTOR,"div[class='alert alert-info rounded']").text.split()[0].strip())
        loops=int(totalnoofitems/15)+1
        print(loops)            
    except:
        loops=0
        print(loops)        
    for loop in range(5):    
        for prod in driver.find_element(By.CSS_SELECTOR, "div[class='col-lg-9 col-md-8 col-sm-12 col-xs-12']").find_elements(By.CSS_SELECTOR,"div[class='row']"):        
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "div[class='col-lg-7 col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME,"a").text)+"\""
            print(Item_Name)
            try:
                Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "div[class='col-lg-7 col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME,"div").text)+"\""
                print(Description)
            except:
                Description=''            
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR, "div[class='owl-item active']").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"    
            
            Location="USA" 	
            try:
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"ul[class='list-unstyled']").find_element(By.TAG_NAME,"strong").text.split('@')[0].strip()
                print(AuctionDate)
            except:
                AuctionDate="00/00/0000"		
            Auctioneer='uselevel'       					
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='owl-item active']").find_element(By.TAG_NAME, 'a').get_attribute('href'))
            print(URL)
            Lot_No=URL[-6:]
            print(Lot_No)
            Auction_Type = 'For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Auctioneer,Location,Auction_Type,Img_URL,AuctionDate,URL,imageName])                  
        try:
            driver.find_element(By.CSS_SELECTOR,"a[title='Next page']").click()
            time.sleep(5)
        except:
            pass        
    if loops==0 or len(data)==0:
        driver.close()
    else:   
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'uselevel_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'uselevel_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    

   