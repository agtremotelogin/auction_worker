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
def frasercanbid(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):  
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)        		
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='active ins_cnt description-info-content']").text)+"\""
            print(Description)
        except:
            Description=''        			
                
        try:
            AuctionDate=driver.find_element(By.XPATH,"//div[@class='tle aucdttle']//h3/p/span").text.split()[0].strip()
            print(AuctionDate)
        except:
            AuctionDate=''	                
                               
        return pd.Series([AuctionDate,Description])		
    driver.get('https://fraser.canbid.com/search')
    time.sleep(10) 
    driver.find_element(By.CSS_SELECTOR,"input[id='advsKey']").send_keys(keyword) 
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[id='advsSearch']").click()
    time.sleep(5)    
    try:        
        loop=int(driver.find_element(By.XPATH,"//div[@class='pagintn']/div[@class='page']").text.split('of')[1].split('.')[0].strip())
        loops=int(loop/100)+1
        print(loop)
    except:
        loops=0             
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
            URL=prod.find_element(By.CSS_SELECTOR,"a[class='yaaa']").get_attribute('href')
            print(URL)
            Auctioneer='frasercanbid'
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
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'               
            data.append([Item_Name,Auctioneer,Auction_Type,Img_URL,URL,Lot_No,Location,imageName])
        try:            
            driver.find_elements(By.LINK_TEXT,"Next")[0].click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','Img_URL','URL','Lot_No','Location','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','Img_URL','URL','Lot_No','Location','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'frasercanbid_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF =datadf            
            datadf.to_csv(os.path.join(processeddataFloderpath,'frasercanbid_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 			