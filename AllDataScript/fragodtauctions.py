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
def fragodtauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Description = driver.find_element(By.CSS_SELECTOR,"div[class='tab-pane active']").text 
            print(Description)
        except:
            Description ='N/A'	       
   
        try:
            Location=driver.find_element(By.XPATH, "//strong[contains(text(),'Location')]").find_element(By.XPATH,"..").text
            print(Location)
        except:
            Location='N/A'			
        	                       
        return pd.Series([Location,Description])	
    driver.get("https://www.fragodtauctions.com/all-auction-lots")
    time.sleep(10)   
    loops=int(driver.find_elements(By.CSS_SELECTOR, "span[class='total']")[0].text)
    print(loops)       
    data=[]    
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='lot lot-tile-two']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "div[class='lot-title']").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR, "img[class='lot-img']").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[class='imgContainer']").get_attribute('href'))
            print(URL)            
            try:
                AuctionDate = prod.find_element(By.CSS_SELECTOR,"div[class='countdown']").text
                print(AuctionDate)
            except:
                AuctionDate="N/A" 
            try:
                Lot_No = prod.find_element(By.CSS_SELECTOR,"div[class='tile-two-lot-number']").text.split()[1]                
                print(Lot_No)
            except:
                Lot_No="N/A"    
            
            Auctioneer='fragodtauctions'
            Auction_Type ='For Auction'
            if URL !='Available':
                data.append([Item_Name,Auctioneer,Auction_Type,AuctionDate,Lot_No,Img_URL,URL])
            else:
                pass            
        try:           
            driver.find_elements(By.CSS_SELECTOR, "a[class='next']")[0].click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','AuctionDate','Lot_No','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','AuctionDate','Lot_No','Img_URL','URL'])        
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]            