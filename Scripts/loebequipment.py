import os
import time
import sys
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
def loebequipment(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)       	
        try:
            Description= "\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='item-details']").text)+"\""
            print(Description)
        except:
            Description='N/A'        
       	try:
            Location=driver.find_element(By.XPATH,"//th[contains(text(),'Location')]").find_element(By.XPATH,"..").text.split('Location')[1].strip()
            print(Location)
        except:
            Location='N/A'	     		
        AuctionDate=''	                       
        return pd.Series([Location,AuctionDate,Description])	
        
    driver.get("https://www.loebequipment.com/inventory/")
    time.sleep(15)    
    try:        
        loops=int(driver.find_element(By.XPATH,"//div[@class='nav-links']/a[last()-1]").text)             
    except:      
        loops=0    
    print(loops)            
    data=[]    
    for lo in range(loops):       
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='card h-100 expandable']"):            
            Item_Name= "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='item-title mt-0']").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='item active']").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.CSS_SELECTOR,"h3[class='item-title mt-0']").find_element(By.TAG_NAME,'a').get_attribute('href')
            Lot_No=prod.find_element(By.CSS_SELECTOR,"div[class='card-body']").find_element(By.TAG_NAME,'p').text.split(':')[1].strip()            
            print(URL)
            print(Lot_No)
            Auctioneer='loebequipment'
            Auction_Type='For Sale'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Auctioneer,Auction_Type,Img_URL,URL,imageName])
        try:
            driver.find_element(By.XPATH,"//div[@class='nav-links']/a[last()]").click()
            time.sleep(5)
        except:
            pass            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'loebequipment_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'loebequipment_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]          