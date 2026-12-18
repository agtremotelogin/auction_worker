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
def mcdougallbay(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        Item_Name="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR, "div[class='inner_left_top']").find_element(By.TAG_NAME,'h2').text)+"\""
        Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR, "div[class='inner_left_top']").find_element(By.TAG_NAME,'h2').text)+"\""
        print(Item_Name)
        try:
            Img_URL=driver.find_element(By.CSS_SELECTOR, "div[class='top_left']").find_element(By.TAG_NAME,'img').get_attribute('src')
            print(Img_URL)
        except:
            Img_URL="N/A"    
        try:
            Location=driver.find_element(By.XPATH,"//font[contains(text(), 'Location: ')]").text.split('Location:')[1].strip()
            print(Location)
        except:
            Location="N/A" 	
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"div[id='lblLotEndTime']").text.split('(Ends')[1].split()[0]
            print(AuctionDate)
        except:
            AuctionDate="N/A"		
        Auctioneer='mcdougallbay'        
        Lot_No=URL.split('=')[1]				
     
        Auction_Type = 'For Auction'
        
        return pd.Series([Lot_No,Item_Name,Description,Auctioneer,Location,Auction_Type,Img_URL,AuctionDate])    
    driver.get("https://www.mcdougallbay.com/search.php?tab=all&category=&search=&location=&sortbid=Closing")
    time.sleep(10)
    SCROLL_PAUSE_TIME = 3
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:    
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_PAUSE_TIME)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height
        
    data=[]  
    print(len(driver.find_elements(By.CSS_SELECTOR, "div[class='details details2']")))    
    for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='details details2']"):
        URL=uniqueLotNo(prod.find_element(By.TAG_NAME,'a').get_attribute('href'))
        print(URL)        
        if URL !='Available':
            data.append([URL])
        else:
            pass        
    
    datadf=pd.DataFrame(data,columns=['URL'])
    lengthOfDataFrame=pd.DataFrame(data,columns=['URL'])      
    if len(datadf)==0:
        driver.close()
    else:
        datadf[['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
        datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
        FinalInsertedCount=datadf             
        FinalInsertedCountDF =datadf           
        driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    

   