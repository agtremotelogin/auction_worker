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
def heavysalvage(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()        
    driver.get("https://www.heavysalvage.com/listings")
    time.sleep(10) 
    data=[]    
    for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='card card--listing bg-gray-lighter']"):        
        Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h4[class='card-title']").text)+"\""
        Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h4[class='card-title']").text)+"\""
        print(Item_Name)
        try:
            Img_URL=prod.find_element(By.CSS_SELECTOR, "img[class='img-fluid']").get_attribute('src')
            print(Img_URL)
        except:
            Img_URL="N/A"    
        try:
            Location=prod.find_element(By.XPATH,"//strong[contains(text(), 'Location: ')]").find_element(By.XPATH,"..").text.split('Location:')[1].strip()
            print(Location)
        except:
            Location="N/A" 	
        try:
            AuctionDate=prod.find_element(By.XPATH,"//strong[contains(text(), 'Ends:')]").find_element(By.XPATH,"..").text.split()[1].strip()
            print(AuctionDate)
        except:
            AuctionDate="N/A"		
        Auctioneer='heavysalvage'        
        try:
            Lot_No=prod.find_element(By.XPATH,"//strong[contains(text(), 'HSID:')]").find_element(By.XPATH,"..").text.split()[1].strip()
            print(Lot_No)
        except:			
            Lot_No='N/A'					
        URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"h4[class='card-title']").find_element(By.TAG_NAME, 'a').get_attribute('href'))
        print(URL)
        Auction_Type = 'For Auction'
        if URL !='Available':
            data.append([Lot_No,Item_Name,Description,Auctioneer,Location,Auction_Type,Img_URL,AuctionDate,URL])
        else:
            pass        
    
    datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL'])
    lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL'])    
    if len(datadf)==0:
        driver.close()
    else:
        datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
        FinalInsertedCount=datadf             
        FinalInsertedCountDF =datadf           
        driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
         
    

   