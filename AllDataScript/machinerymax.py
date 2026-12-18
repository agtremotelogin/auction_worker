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
def machinerymax(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window() 
    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_element(By.XPATH, "//ul[@class='detail__custom-fields list-unstyled']/li[1]/span[2]").text
        except: 
            Location="N/A" 
        print(Location)
        try:
            Description = driver.find_element(By.CSS_SELECTOR, "div[class='panel-body description']").text
            print(Description)
        except:					
            Description = "N/A"	
        try:
            AuctionDate = driver.find_element(By.CSS_SELECTOR, "span[class='awe-rt-endingDTTM']").text
            print(AuctionDate)
        except:					
            AuctionDate = "N/A"	            
        return pd.Series([Location,Description,AuctionDate])
    
  
    driver.get("https://machinerymax.com/Browse")
    time.sleep(10)
    try:
        loops=int(driver.find_element(By.XPATH,"//ul[@class='pagination']/li[last()-1]/a").text)
    except:
        loops=0
    data=[]    
    for lo in range(loops):    
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='panel panel-default clearfix listing']"):
            Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h1[class='title']").find_element(By.TAG_NAME, 'a').text.strip())+"\""
            print(Item_Name)                
            Auctioneer = "machinerymax"
            Auction_Type ="For Auction"                
            URL = uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "h1[class='title']").find_element(By.TAG_NAME, 'a').get_attribute('href'))
            print(URL)              			
            Lot_No=URL.split('LotDetails/')[1].split('/')[0]
            try:
                Img_URL = prod.find_element(By.CSS_SELECTOR, "img[alt='Listing Image']").get_attribute('src')
                print(Img_URL)                    
            except:				
                Img_URL =""     
            if URL !='Available':    			
                data.append([Lot_No, Item_Name, Auction_Type, Auctioneer, Img_URL, URL])
            else:
                pass
        try:
            driver.find_element(By.XPATH, "//ul[@class='pagination']/li[last()]/a").click()
            time.sleep(5)
        except:
            pass                
				
    if loops==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Auction_Type', 'Auctioneer', 'Img_URL', 'URL'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Auction_Type', 'Auctioneer', 'Img_URL', 'URL'])        
        if len(datadf)==0:
            driver.close()
        else:   
            datadf[['Location','Description','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 


    