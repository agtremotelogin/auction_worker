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
from filterScripts import filterdataframe,removeSpecialChars 
def Oilpatchsurplus(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get("https://oilpatchsurplus.com/")
    time.sleep(10)
    driver.find_element(By.ID,"search_keywords").send_keys(keyword)
    time.sleep(2)	
    driver.find_element(By.CSS_SELECTOR,"button[class='button expanded']").click()
    time.sleep(10)
    try:
        totalnoofitems=int(driver.find_element(By.CSS_SELECTOR,"header[class='page-header row columns']").find_element(By.TAG_NAME,'h1').text.split()[0])
    except:
        totalnoofitems=0
    print(totalnoofitems)
    if totalnoofitems==0:
        loops=0
    else:
        loops=int((totalnoofitems-1)/10)+1
    data=[]  
    for loop in range(loops):        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='column']"):            
            Lot_No=prod.find_element(By.TAG_NAME, "article").get_attribute('data-id')
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h2[class='h4 entry-title']").find_element(By.TAG_NAME,'a').text)+"\""
            URL=prod.find_element(By.CSS_SELECTOR,"h2[class='h4 entry-title']").find_element(By.CSS_SELECTOR,'a').get_attribute('href')
            Auctioneer='Oilpatchsurplus'
            Auction_Type='For Auction'                			
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='item-cover entry-cover has-image']").get_attribute('style').split('url(')[1].split(')')[0]
            except:
                Img_URL='Not Available'
            try:
                Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='entry-content subheader']").text)+"\""
            except:
                Description='Not Available'					
            try:
                AuctionListed=prod.find_element(By.CSS_SELECTOR,"li[class='listing-date fa-icon fa-clock-o']").text
            except:
                AuctionListed=''		
            AuctionDate="Auction Listed:"+AuctionListed
            Location="USA"
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,imageName])
        try:            
            driver.find_element(By.CSS_SELECTOR,"a[class='next page-numbers']").click()
            time.sleep(10)
        except:
            pass	
            
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'AuctionDate', 'Auction_Type', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'AuctionDate', 'Auction_Type', 'Auctioneer', 'URL', 'Img_URL','imageName'])	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:    
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'Oilpatchsurplus_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 	