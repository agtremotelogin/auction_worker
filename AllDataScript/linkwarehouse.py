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
def linkwarehouse(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    	
    driver.get("https://www.linkwarehouse.com/#!/search?query=&tree=&page=0")
    time.sleep(20)   
    loops=int(driver.find_element(By.CSS_SELECTOR, "li[id='pagination-top--total']").find_element(By.TAG_NAME,"span").text.split('of ')[1])
    print(loops)       
    data=[]    
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='grid-item grid-container--item thumbnail timedItemundefined']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "a[id^='itemsDetailsTitleLink']").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR, "img[class='grid-item--thumbnail']").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[id^='itemsDetailsTitleLink']").get_attribute('href'))
            print(URL)            
            try:
                AuctionDate = prod.find_element(By.CSS_SELECTOR,"strong[id^='timeLeft']").text.split('from')[0].split('on')[1].strip()
                print(AuctionDate)
            except:
                try:
                    AuctionDate = prod.find_element(By.CSS_SELECTOR,"strong[id^='timeLeft']").text.split('at')[0].split('on')[1].strip()
                except:
                    AuctionDate=""                
            Lot_No=URL[-6:]
            try:
                Description = prod.find_element(By.CSS_SELECTOR,"div[class='grid-content--info grid-item--grow grid-item--no-shrink']").text 
                print(Description)
            except:
                Description ='N/A'
            Location=""    
            Auctioneer='linkwarehouse'
            Auction_Type ='For Auction'
            if URL !='Available':
                data.append([Item_Name,Auctioneer,Auction_Type,AuctionDate,Lot_No,Img_URL,URL,Description,Location])
            else:
                pass            
        try:           
            driver.find_element(By.XPATH, "//li[@id='pagination-top--next']/a/span").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','AuctionDate','Lot_No','Img_URL','URL','Description','Location'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','AuctionDate','Lot_No','Img_URL','URL','Description','Location'])        
        if len(datadf)==0:
            driver.close()
        else:		
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
        