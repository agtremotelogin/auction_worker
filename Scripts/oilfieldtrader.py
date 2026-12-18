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
def oilfieldtrader(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get("https://www.oilfieldtrader.com/listings/search")
    time.sleep(5) 		
    driver.find_element(By.CSS_SELECTOR,"input[name='keywords']").send_keys(keyword)
    time.sleep(2)  			
    time.sleep(2)     
    driver.find_element(By.CSS_SELECTOR,"button[class='ts-button faceted-search']").click()
    time.sleep(5)
    if driver.find_element(By.XPATH,"//span[contains(text(), 'No Listings Found')]"):
        loopNoOfTime=0	
    else:  
        try:
            totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"h1[class='list-title']").find_element(By.CSS_SELECTOR,"span[class='list-listings-count']").text.split('of ')[1].split(' ')[0].strip())
            loopNoOfTime=int(totalNoOfItemsOnSite/25)+1
        except:
            loopNoOfTime=0  
        print(totalNoOfItemsOnSite)
    data=[]
    for lo in range(1):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='list-listing-wrapper']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='listing-portion-title']").text)+"\""
            Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='listing-portion-title']").text)+"\""
            #print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='listing-image-blur']").find_element(By.TAG_NAME,'img').get_attribute('src')
                #print(Img_URL)
            except:
                Img_URL="N/A"    
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"div[class='machine-location']").text
                #print(Img_URL)
            except:
                Location="N/A" 	
            try:
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[class='add-update-time']").text
                #print(Img_URL)
            except:
                AuctionDate="For Sale"		
            try:
                Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='listing-dealer-info']").find_element(By.CSS_SELECTOR,"span[class='spec-value']").text
                #print(Img_URL)
            except:
                Auctioneer='oilfieldtrader'	
            try:
                Lot_No=prod.find_element(By.CSS_SELECTOR,"").get_attribute('href').split('for-sale/')[1].split('/')[0]
                #print(Img_URL)
            except:
                try:
                    Lot_No=prod.find_element(By.CSS_SELECTOR,"a[class='list-listing-title-link']").get_attribute('href').split('online/')[1].split('?')[0]
                    #print(Img_URL)
                except:			
                    Lot_No='N/A'					
            URL=prod.find_element(By.CSS_SELECTOR,"a[class='list-listing-title-link']").get_attribute('href')
            #print(URL)
            Auction_Type = 'For Sale'
            data.append([Lot_No,Item_Name,Description,Auctioneer,Location,Auction_Type,Img_URL,AuctionDate,URL])
        try:
            if((lo+2)<loopNoOfTime):
                driver.find_element(By.LINK_TEXT,'Next').click()
                time.sleep(10)
        except:
            pass
            
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'oilfieldtrader_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'oilfieldtrader_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]   
    

    
    
    