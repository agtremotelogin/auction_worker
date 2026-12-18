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
def taylorandmartin(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get('https://www.taylorandmartin.com/live-auctions?')
    time.sleep(15)
    SCROLL_PAUSE_TIME = 10    
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:    
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_PAUSE_TIME)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height
        
    data=[]    
    for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='equipment prebid']"):        
        Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='equipment-body']").find_element(By.TAG_NAME,'a').text)+"\""
        print(Item_Name)
        Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='equipment-body']").find_element(By.TAG_NAME,'a').text)+"\""			
        try:
            Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='equipment-header']").find_element(By.TAG_NAME,'img').get_attribute('src')
            print(Img_URL)			
        except:
            Img_URL=''
        URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='equipment-body']").find_element(By.TAG_NAME,'a').get_attribute('href'))
        print(URL)
        Lot_No=URL[-6:]
        try:
            Location=prod.find_element(By.XPATH,"//dt[contains(text(), 'Location')]").find_element(By.XPATH,'..').text.split('Location')[1].strip()
            print(Location)
        except:
            Location='N/A'
        try:
            AuctionDate=prod.find_element(By.XPATH,"//dt[contains(text(), 'Date')]").find_element(By.XPATH,'..').text.split()[1].strip()
            print(AuctionDate)			
        except:
            AuctionDate='N/A'             
        Auctioneer='taylorandmartin'
        Auction_Type='For Auction'
        if URL !='Available':
            data.append([Lot_No,Item_Name,Description,Auction_Type,Auctioneer,Img_URL,URL,Location,AuctionDate])
        else:
            pass        
           
    if len(data)==0:
        driver.close()
        pass
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No','Item_Name','Description','Auction_Type','Auctioneer','Img_URL','URL','Location','AuctionDate'])
        lengthOfDataFrame= pd.DataFrame(data, columns=['Lot_No','Item_Name','Description','Auction_Type','Auctioneer','Img_URL','URL','Location','AuctionDate'])        
        if len(datadf)==0:
            driver.close()
        else:            
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]      
