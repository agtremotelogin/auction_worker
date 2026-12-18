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
def dowinvestmentrecovery(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()        
    driver.get("http://www.dowinvestmentrecovery.com/mAllitems.cfm?menuid=m&subject=1&side=0")
    time.sleep(10) 
    data=[]
    print(driver.find_elements(By.XPATH, "//tbody/tr[@valign='top']")[2:])    
    for prod in driver.find_elements(By.XPATH, "//tbody/tr[@valign='top']")[2:]:
        try:
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CLASS_NAME, "txtb").text)+"\""
        except:
            Item_Name=""     
        try:    
            Description="\""+removeSpecialChars(prod.find_element(By.CLASS_NAME, "txtb").text)+"\""
        except:
            Description=''
        print(Item_Name)
        try:
            Img_URL=prod.find_element(By.CSS_SELECTOR, "td[class='photo']").find_element(By.TAG_NAME,"img").get_attribute('src')
            print(Img_URL)
        except:
            Img_URL="N/A"    
        try:
            Location=prod.find_element(By.CSS_SELECTOR,"td[data-th=' Location: ']").text
            print(Location)
        except:
            Location="N/A" 	
        AuctionDate=""		
        Auctioneer='dowinvestmentrecovery'        
        try:
            Lot_No=prod.find_element(By.CSS_SELECTOR,"a[class='collink0']").text
            print(Lot_No)
        except:			
            Lot_No='N/A'
        try:            
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='collink0']").get_attribute('href'))
        except:
            URL=''
        print(URL)
        Auction_Type = 'For Sell'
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

   