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
def auctionbyobrien(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(url):
        driver.get(url)
        time.sleep(2)
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='panel-body description']").text)+"\""
            print(Description)
        except: 
            Description="N/A"
        try:
            date_time_str=driver.find_element(By.CSS_SELECTOR,"h1[class='event-title']").find_element(By.TAG_NAME,"a").text.split("-")[0].strip()
        except: 
            try:
                auctiondateRow=driver.find_element(By.CSS_SELECTOR,"span[class='awe-rt-endingDTTM']").text
                date_time_str = ' '.join(map(str,auctiondateRow.split(' ')[1:4]))
            except:			
                AuctionDate="00/00/0000" 
        try:
            AuctionDate =datetime.strptime(date_time_str, '%B %d, %Y').strftime('%m/%d/%Y')
        except:
            try:
                AuctionDate = datetime.strptime(date_time_str, '%b %d, %Y').strftime('%m/%d/%Y')
            except:     
                AuctionDate="00/00/0000"   
        print(AuctionDate)        
        driver.find_element(By.CSS_SELECTOR,"div[class='col-sm-7 col-md-9 clearfix']").find_element(By.TAG_NAME,"p").find_element(By.TAG_NAME,"a").click()
        time.sleep(3)        
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"div[class='col-xs-12 col-md-8']").find_elements(By.TAG_NAME,"p")[1].text.strip().split('LOCATED')[1].split('.')[0]
            print(Location)
        except: 
            try:        
                Location=driver.find_element(By.CSS_SELECTOR,"div[class='col-xs-12 col-md-8']").find_elements(By.TAG_NAME,"p")[1]
                print(Location)
            except: 
                Location="N/A"             
        return pd.Series([Description,AuctionDate,Location])
    
    
    driver.get("https://online.auctionsbyobrien.com/Browse?CategoryID=9&StatusFilter=active_only&ListingTimeOrigin=ending&ListingTimeHours=168")
    time.sleep(5)
    loops=''    
    try:    
        loops=int(driver.find_element(By.XPATH,"//ul[@class='pagination']/li[last()-1]/a").text.strip())
    except:
        loops=0  
    data=[]    
    for lo in range(loops):
        #actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='panel panel-default']"):
            #actions.move_to_element(prod).perform()
            try:
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h1[class='galleryTitle gallery_shortTitle']").find_element(By.TAG_NAME,"a").text)+"\""
                print(Item_Name)
            except:
                Item_Name=''
            try:    
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='galleryImage Aspect43 galleryImage__cropped']").find_element(By.TAG_NAME,"a").find_element(By.TAG_NAME,"img").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL=''
            try:              
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"h1[class='galleryTitle gallery_shortTitle']").find_element(By.TAG_NAME,"a").get_attribute('href'))
                print(URL)
            except:
                URL=''
            Lot_No=URL[-8:]            
            Auctioneer='auctionbyobrien'
            Auction_Type = 'For Auction'
            if URL !='Available':
                data.append([Lot_No,URL,Img_URL,Item_Name,Auction_Type,Auctioneer])
            else:
                pass            
        try:
            driver.find_element(By.XPATH,"//ul[@class='pagination']/li[last()]/a").click()
            time.sleep(10)
        except:
            pass            
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Auction_Type','Auctioneer'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Auction_Type','Auctioneer'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 