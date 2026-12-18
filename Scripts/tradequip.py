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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def tradequip(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get("https://www.tradequip.com/")
    time.sleep(10)    
    driver.find_element(By.CSS_SELECTOR,"input[id='keyword_search_box']").send_keys(keyword)
    time.sleep(2)    
    driver.find_element(By.CSS_SELECTOR,"button[class='keyword_search_button']").click()
    time.sleep(5)    
    try:
        totalNoOfItemsOnSite=int(driver.find_element(By.XPATH,"//div[@class='search_options']/h2").text.split('of')[1].split('results')[0].strip())        
        loopNoOfTime=int(totalNoOfItemsOnSite/24)+1
    except:
        loopNoOfTime=0        
    data=[]
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='col-xxl-3 col-xl-4 col-lg-6 col-md-6 col-sm-12']"):
            try:
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='lst-title']").find_element(By.TAG_NAME,'a').text)+"\""
            except:
                Item_Name="N/A"		    
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='appear img-responsive']").get_attribute('data-src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='lst-title']").find_element(By.TAG_NAME,'a').get_attribute('href')
            #print(URL)
            try:
                Lot_No=prod.find_element(By.CSS_SELECTOR,"div[class='result_listing result']").get_attribute('data-listing_id')
            except:
                Lot_No=""
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"span[itemprop='addressRegion']").text
            except:
                Location='N/A'
            try:
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"div[class='col-lg-7 col-md-6 col-sm-6 col-xs-6 col-6 txt-price']").text
            except:
                AuctionDate='For Sale'				
            Auctioneer='tradequip'
            Auction_Type = 'For Sale'
            Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='description']").text)+"\""
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Auctioneer,Location,Auction_Type,Img_URL,AuctionDate,URL,imageName])
        try:
            if((lo+2)<loopNoOfTime):
                driver.find_element(By.LINK_TEXT,str(lo+2)).click()
                time.sleep(7)
        except:
            try:
                if((lo+2)<loopNoOfTime):			
                    driver.find_element(By.LINK_TEXT,">").click()
                    time.sleep(7)
            except:
                pass
            
    if loopNoOfTime==0 or len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'tradequip_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'tradequip_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]   
    

    
    
    