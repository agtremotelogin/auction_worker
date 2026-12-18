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
from filterScripts import filterdataframe,removeSpecialChars
def equiplincauctions(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Description = driver.find_element(By.CSS_SELECTOR,"div[id='extnotes']").text 
            print(Description)
        except:
            Description ='N/A'	       
   
        try:
            Location=driver.find_element(By.CSS_SELECTOR, "div[class='physical-location']").text.split('in ')[1]
            print(Location)
        except:
            Location='N/A'			
        	                       
        return pd.Series([Location,Description])	
    driver.get("https://www.equiplincauctions.com/inv/")
    time.sleep(10)   
    loops=int(driver.find_element(By.CSS_SELECTOR, "span[class='show-for-medium']").text.split('OF ')[1])
    print(loops)       
    data=[]    
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='cell listing']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "a[class='listing-title']").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR, "img[class='thumb']").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.CSS_SELECTOR, "a[class='listing-title']").get_attribute('href')
            print(URL)
            
            try:
                AuctionDate = prod.find_element(By.CSS_SELECTOR,"span[class='price']").text
                print(AuctionDate)
            except:
                AuctionDate="N/A" 
            try:
                Lot_No = prod.find_element(By.CSS_SELECTOR,"div[class='listing-subtitle']").text.split()[1]                
                print(Lot_No)
            except:
                Lot_No="N/A"    
            
            Auctioneer='equiplincauctions'
            Auction_Type ='For Auction'
            data.append([Item_Name,Auctioneer,Auction_Type,AuctionDate,Lot_No,Img_URL,URL])
        try:           
            driver.find_element(By.CSS_SELECTOR, "a[class='page next']").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','AuctionDate','Lot_No','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','AuctionDate','Lot_No','Img_URL','URL'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'equiplincauctions_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf              
            datadf.to_csv(os.path.join(processeddataFloderpath,'equiplincauctions_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount)]            