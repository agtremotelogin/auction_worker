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
def njgallivan(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):   
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()   
    driver.get("https://njgallivan.com/?_per_page=24")
    time.sleep(10)    
    if driver.find_elements(By.CSS_SELECTOR,"article[class='auc-listing listing-details auc-listing--row']"):
        loops=1
        print(loops)
    else:
        loops=0
        print(loops)        
    
    data=[]
    for loop in range(loops):
        for item in driver.find_elements(By.CSS_SELECTOR,"article[class='auc-listing listing-details auc-listing--row']"):
            try:        
                Lot_No=item.find_element(By.CSS_SELECTOR,"span[class='auc-num']").text.split("#")[1].strip()
                print(Lot_No)
            except:
                Lot_No=''             
            URL=uniqueLotNo(item.find_element(By.CSS_SELECTOR,"div[class='auc-cta auc-cta--sec']").find_element(By.TAG_NAME,"a").get_attribute('href'))
            print(URL)
            try:
                Img_URL=item.find_element(By.CSS_SELECTOR,"img[class='auc-img']").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL=''            
            Item_Name="\""+removeSpecialChars(item.find_element(By.CSS_SELECTOR,"h2[class='auc-title auc-title--sm']").text.strip())+"\""
            print(Item_Name)   
            try: 
                Description="\""+removeSpecialChars(item.find_element(By.CSS_SELECTOR,"p[class='auc-desc']").text.strip())+"\""
                print(Description)
            except:
                Description=''            
            try:
                AuctionDate =item.find_element(By.CSS_SELECTOR,"div[class='auc-dates__end']").find_element(By.CSS_SELECTOR,"span[class='auc-dates__date']").text
                print(AuctionDate)
            except:
                try:
                    AuctionDate =item.find_element(By.CSS_SELECTOR,"div[class='auc-dates__start']").find_element(By.CSS_SELECTOR,"span[class='auc-dates__date']").text
                    print(AuctionDate)                    
                except:
                    AuctionDate = '00/00/0000'            
            try:
                Location=item.find_element(By.CSS_SELECTOR,"span[class='auc-addr__text']").text
                print(Location)
            except:
                Location='USA'            
            Auction_Type='For Auction'
            Auctioneer='njgallivan'
            print(".....................")
            if URL !='Available':
                data.append([Lot_No,URL,Img_URL,Item_Name,AuctionDate,Auction_Type,Auctioneer,Location,Description])
            else:
                pass     
            
    if loops==0:
        driver.close()       
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','AuctionDate','Auction_Type','Auctioneer','Location','Description'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','AuctionDate','Auction_Type','Auctioneer','Location','Description'])		
        # datadf.to_csv(os.path.join(rawdataFloderpath,'njgallivan_'+keyword+'.csv'),index=False)
        # datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:            
            datadf = datadf[['Lot_No','Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf
            #datadf.to_csv(os.path.join(processeddataFloderpath,'njgallivan_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]  			