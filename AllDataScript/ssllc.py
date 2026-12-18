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
def ssllc(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get("https://ssllc.com/search/?query=&page=1")
    time.sleep(10)    
    totalnoofitemsonsite=int(driver.find_element(By.XPATH, "//div[@class='medium-8 columns main-content']/div/div[2]/p").text.split()[0])
    if totalnoofitemsonsite==0:
        loops=0            
    else:        
        loops=int(totalnoofitemsonsite/10)+1 
               
    data=[]    
    for lo in range(loops):        
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR, "li[class='ais-Hits-item']"):            
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "a[class='black']").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR, "div[class='small-4 columns mb3']").find_element(By.TAG_NAME,"img").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[class='black']").get_attribute('href'))
            print(URL)
            
            Auction_Type ='For Sale'
            try:
                Auctioneer = prod.find_element(By.XPATH, "//div[@class='medium-8 columns mb3']/p[1]/a/span").text
                print(Auctioneer)  
            except:
                Auctioneer = "ssllc"
            try:
                Lot_No=prod.find_element(By.XPATH,"//div[@class='medium-8 columns mb3']/p[3]/span").text
                print(Lot_No)
            except:
                Lot_No=	'N/A'                
            try:
                Description="\""+removeSpecialChars(prod.find_element(By.XPATH, "//div[@class='medium-8 columns mb3']/p[4]/span").text)+"\""
                print(Description)
            except:
                Description='N/A'
            AuctionDate='Sale' 
            Location='N/A'
            if URL !='Available':
                data.append([Item_Name,Auction_Type,Img_URL,URL,Auctioneer,Lot_No,Description,AuctionDate,Location])
            else:
                pass            
        try:
            driver.find_element(By.XPATH, "//ul[@class='ais-Pagination-list']/li[last()]/a").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auction_Type','Img_URL','URL','Auctioneer','Lot_No','Description','AuctionDate','Location'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auction_Type','Img_URL','URL','Auctioneer','Lot_No','Description','AuctionDate','Location'])        
        if len(datadf)==0:
            driver.close()
        else:            
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]            