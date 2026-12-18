import os
import time
from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import pandas as pd
import re
from selenium.webdriver.common.action_chains import ActionChains
import numpy as np
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from datetime import datetime
from datetime import date
import glob
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
options = Options()
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from path import Path
import logging
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def platinummachines(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find(By.CSS_SELECTOR, "div[class='address']").text
        except: 
            Location="N/A" 
        print(Location)
        try:
            Img_URL = driver.find_element(By.CSS_SELECTOR, "img[class='img-fluid w-100']").get_attribute('src')
            print("img1",Img_URL)
        except:					
            Img_URL = "N/A"			
        return pd.Series([Location,Img_URL])
  
    driver.get("https://platinummachines.com/equipment?cond=used")
    time.sleep(10)    
    loops=""
    if driver.find_elements(By.XPATH, "//div[contains(text(), 'There are no results for this search.')]"):
        totalNoOfItemsInPage=0
        loops=0
    else:
       loops=int(driver.find_element(By.CSS_SELECTOR,"small[class='text-secondary']").text.split('of')[1].split()[0].strip())
    
    data=[]       
    for lo in range(loops):        
        print(len(driver.find_elements(By.ID, "directory-asset")))            
        for prod in driver.find_elements(By.ID, "directory-asset"):
            try:
                Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h4[class='fw-bold fs-5 text-black mb-1']").text)+"\""
                print(Item_Name)
            except:
                Item_Name=''            
            try:
                Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "div[class='col p-3 d-flex flex-column position-static']").find_element(By.CSS_SELECTOR,"p[class='mt-0']")[2].text.strip())+"\""
                print(Description)                
            except:				
                Description = ""                 
            Auctioneer = "platinummachines"
            Auction_Type ="For Sale"
            URL = uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "div[class='col-lg-8']").find_element(By.TAG_NAME, 'a').get_attribute('href'))
            print("URL1",URL)
            try:
                AuctionDate = prod.find_element(By.CSS_SELECTOR, "div[class='condition']").text                    
            except:				
                AuctionDate ="N/A"				
            try:
                Lot_No = prod.find_element(By.XPATH, "//div/div/div[2]/p[1]").text.split(':')[1].strip() 
                print(Lot_No)
            except:				
                Lot_No ="N/A" 
            if URL !='Available':                  			
                data.append([Lot_No, Item_Name, Description, AuctionDate, Auction_Type, Auctioneer, URL])
            else:
                pass            
        try:    
            driver.get("https://platinummachines.com/equipment?page="+str(lo+2))
            time.sleep(10)
        except:
            pass        
				
    if loops==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL'])	        
        if len(datadf)==0:
            driver.close()
        else:   
            datadf[['Location','Img_URL']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 


    