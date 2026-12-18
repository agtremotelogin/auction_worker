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
def nebraskaprepequipment(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No = prod.find_element(By.CSS_SELECTOR, "div[id='tab1']").find_elements(By.TAG_NAME,'div')[1].text.strip()
            #print("Lot_No1",Lot_No)
        except:				
            Lot_No ="N/A" 
        print(Lot_No)			
        try:
            Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "div[id='tab1']").text.strip())+"\""
        except:				
            Description = ""      
        print(Description)		
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR, "span[class='theme-money large-title']").text
        except:
            AuctionDate ="For Sale"                
        return pd.Series([Lot_No,Description,AuctionDate])    
    
    driver.get("https://nebraskaprepequipment.com/collections/all")
    time.sleep(5)    
    loop=""   	
    try:
        driver.find_element(By.XPATH, "//div[contains(text(), 'Your search for "+keyword+" did not yield any results.')]")
        loop=False	
    except:
        data=[]
        loop=True
        while loop:
            noofprod1 = len(driver.find_elements(By.CSS_SELECTOR, "div[class='product-block one-quarter small-down--one-half grid-flex__item  js-contains-quickbuy']"))
            print(noofprod1)
            for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='product-block one-quarter small-down--one-half grid-flex__item  js-contains-quickbuy']"):
                try:
                    Img_URL = prod.find_element(By.CSS_SELECTOR, "img[class='rimage__image fade-in lazyautosizes lazyloaded']").get_attribute('srcset').split(',')[0]
                    print("img1",Img_URL)
                except:					
                    Img_URL = "N/A"
                Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "a[class='product-block__title-link']").text.strip())+"\""
                print(Item_Name)
                Auctioneer = "nebraskaprepequipment"
                Auction_Type ="For Sale"
                URL = uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[class='product-block__title-link']").get_attribute('href'))
                print("URL1",URL)
                Location="nebraska"
                if URL !='Available': 
                    data.append([Item_Name, Auction_Type, Auctioneer,Location, URL, Img_URL])
                else:
                    pass                
            try:
                driver.find_element(By.CSS_SELECTOR, "span[class='next']").find_element(By.TAG_NAME, 'a').click()
                time.sleep(10)
            except:
                pass				
            loop=False            
			
    if loop==False:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auction_Type','Auctioneer','Location','URL','Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auction_Type','Auctioneer','Location','URL','Img_URL'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Lot_No','Description','AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    