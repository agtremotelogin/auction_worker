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
from datetime import date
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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def liveAuctionWorld(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):  
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            date_time_str=driver.find_element(By.ID, 'countdown_datetime').text.split('@')[0].strip()			
            #date_time_str = 'April 20, 2022' 
        except:
            today=date.today()
        try:
            AuctionDate = datetime.strptime(date_time_str, '%Y %b %d').strftime('%m/%d/%Y')
        except:
            try:        
                AuctionDate = datetime.strptime(date_time_str, '%Y %B %d').strftime('%m/%d/%Y') 
            except: 
                AuctionDate = today.strftime('%m/%d/%Y')            
        #print(AuctionDate)
        return pd.Series([AuctionDate])        
    driver.get("https://www.liveauctionworld.com")
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[id='txtHomeSearch']").send_keys(keyword) 
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"a[class='searchbutton']").click()
    time.sleep(5)
    try:
        driver.find_element(By.ID, "TB_closeWindowButton").click()
        time.sleep(5)
    except:
        pass   
    try:
        loops = int(driver.find_elements(By.XPATH, "//span[@class='pagingbar_pages']/a[last()]")[1].text.strip())
        print(loops)        
    except:
        loops = 0
        
    data = []
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(5)
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='row']"):
            try:
                Img_URL = prod.find_element(By.CSS_SELECTOR,"img[class='thumbnail']").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL=""
            try:                 
                Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"span[class='heading']").text)+"\""
                print(Item_Name)
            except:
                Item_Name=''                        
            Description = ''
            try:
                URL = prod.find_element(By.CSS_SELECTOR,"span[class='heading']").find_element(By.TAG_NAME,"a").get_attribute('href')
                print(URL)
            except:
                URL=''
            try:             
                Lot_No = prod.find_element(By.CLASS_NAME, 'lotnum').text
                print(Lot_No)
            except:
                Lot_No='NA' 
            try:             
                Location = prod.find_element(By.CSS_SELECTOR,"div[class='location']").text
                print(Location)
            except:
                Location=''    
            try:             
                Auctioneer = prod.find_element(By.CLASS_NAME, 'auctioneer').text
                print(Auctioneer)
            except:
                Auctioneer=''                    
            
            Auction_Type = 'For Auction'            
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No, Item_Name, Description,  Location, Auction_Type, Auctioneer, URL, Img_URL,imageName])                
              
        try:
            driver.find_element(By.CSS_SELECTOR,"span[class='pagingbar_next']").find_element(By.TAG_NAME,"a").click()
            time.sleep(5)
        except:
            pass
    if loops==0:
         driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'Auctioneer', 'URL', 'Img_URL','imageName'])        
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        datadf.to_csv(os.path.join(rawdataFloderpath,'liveauctionworld_'+keyword+'.csv'),index=False)
        if len(datadf)==0:
            driver.close()
        else:  
           datadf[['AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
           datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
           FinalInsertedCount=datadf 
           FinalInsertedCountDF=datadf		   
           datadf.to_csv(os.path.join(processeddataFloderpath,'liveauctionworld_'+keyword+'.csv'),index=False)
           driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 