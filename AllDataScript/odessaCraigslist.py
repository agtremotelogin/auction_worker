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
def odessaCraigslist(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)    
        try:
            driver.find_element(By.CSS_SELECTOR, "time[class='date timeago']").click()
            time.sleep(1)
            AuctionDate=driver.find_element(By.CSS_SELECTOR, "time[class='date timeago abs']").text
        except:
            AuctionDate='N/A'            
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.ID,"postingbody").text)+"\""
        except:
            Description='N/A'               
        return pd.Series([AuctionDate,Description])
    driver.get("https://odessa.craigslist.org/search/sss")
    time.sleep(10)
    time.sleep(10)
    time.sleep(10)    
    try:
        loops=int(driver.find_element(By.XPATH, "//div[@class='cl-search-paginator']/span[@class='cl-page-number']").text.split('of')[1].replace(",","").strip())            
    except:
        loops = 0
    print(loops)       
    data=[]
    for lo in range(loops):        
        for prod in driver.find_elements(By.CSS_SELECTOR, "li[class='cl-search-result cl-search-view-mode-gallery']"):
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "a[class='titlestring']").text)+"\""
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[class='titlestring']").get_attribute('href'))
            Lot_No=URL.split('.html')[0][-10:]
            try:
                Img_URL=prod.find_element(By.TAG_NAME,'img').get_attribute('src')
            except:
                Img_URL='Image Not Available'
            try:
                Location=prod.find_element(By.CSS_SELECTOR, "div[class='meta']").text
            except: 
                Location="Not Available"
            Auctioneer=	'odessa.craigslist'
            Auction_Type='For Sale'
            if URL !='Available': 
                data.append([Lot_No,Item_Name,URL,Img_URL,Location,Auctioneer,Auction_Type])
            else:
                pass            
                
        try:
            driver.find_element(By.CSS_SELECTOR, "a[class='button next']").click()
            time.sleep(10)
        except:
            pass            
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','URL','Img_URL','Location','Auctioneer','Auction_Type'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','URL','Img_URL','Location','Auctioneer','Auction_Type'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['AuctionDate','Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]	
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    
        
    