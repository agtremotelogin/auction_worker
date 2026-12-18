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
def jeffmartinauctioneers(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(5)        
        try:
            Description="\""+removeSpecialChars(find_element(By.CSS_SELECTOR,"span[id='desc-generated-attrs']").text)+"\""	
            print(Description)
        except:
            Description=""
        try:    
            driver.find_element(By.XPATH,"//a[contains(text(), 'Item Location')]").click() 
            time.sleep(5)               
        except:  
            pass
        try:
            Location=driver.find_element(By.XPATH,"div[class='tab-pane active']").text.strip()
            print(Location)
        except:
            Location="N/A"       		    
               		
        return pd.Series([Location,Description])	
    driver.get("https://www.jeffmartinauctioneers.com/all-auction-lots")
    time.sleep(15) 
    
    if driver.find_elements(By.XPATH,"//p[contains(text(), 'No auctions found')]"):
        loops=0        
    else:
        loops=int(driver.find_element(By.XPATH,"//div[@class='controls controls-bottom']/div/div[2]/span[last()]").text)             
    data=[]  
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='lot']"):
            actions.move_to_element(prod).perform()
            try:
                Img_URL = prod.find_element(By.CSS_SELECTOR, "img[class='lot-img']").get_attribute('src')
                print(Img_URL)
            except:				
                Img_URL = "N/A"
            Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "p[class='lot-title']").find_element(By.TAG_NAME, 'strong').text.strip())+"\""
            print(Item_Name)
            try:
                AuctionDate = prod.find_element(By.CSS_SELECTOR,"div[class='auction-end-time']").find_element(By.TAG_NAME,'time').text.strip()
                print(AuctionDate)
            except:
                AuctionDate="Completed"
            Auctioneer = "jeffmartinauctioneers"
            Auction_Type ='For Auction'                      
            try:
                URL = uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='details-link']").get_attribute('href'))
                print(URL)
            except:				
                URL ="N/A"
            Lot_No=URL.split('lot/')[1][:6]
            if URL !='Available':            
                data.append([Lot_No, Item_Name, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL])
            else:
                pass             
        try:
            driver.find_element(By.XPATH,"//div[@class='controls controls-bottom']//a[last()]").click()
            time.sleep(5)
        except:
            pass
			
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No', 'Item_Name', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])        
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
        
