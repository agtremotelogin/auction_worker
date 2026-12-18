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
def bidonequipment(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()      
    driver.get("https://www.bid-on-equipment.com/")
    time.sleep(5) 		
    driver.find_element(By.CSS_SELECTOR,"input[id='MainSearchText']").send_keys(keyword)
    time.sleep(2)  			
    time.sleep(2)     
    driver.find_element(By.CSS_SELECTOR,"button[id='MainSearchButton']").click()
    time.sleep(10)
    loopNoOfTime=''
    try:
        loopNoOfTime=int(driver.find_element(By.XPATH,"//div[@class='ListPagination pagination-top']/ul[@class='pagination']/li[last()-2]/a").text)        
    except:		   
        loopNoOfTime=0          	
    data=[]
    for lo in range(loopNoOfTime):        
        for prod in driver.find_element(By.CSS_SELECTOR,"div[class='wrap-grid-right']").find_element(By.TAG_NAME,'ul').find_elements(By.TAG_NAME,'li'):
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"span[class='product-name']").text)+"\""
            Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"span[class='product-name']").text)+"\""
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"span[class='product-image lazyloadoff2']").get_attribute('style').split('url("')[1].split('");')[0]   
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.CSS_SELECTOR,"span[class='product']").find_elements(By.TAG_NAME,'a')[1].get_attribute('href')
            print(URL)
            try:
                Lot_No=prod.get_attribute('id')
            except:
                Lot_No=URL.split('scale-fillers/')[1].split('~')[0]
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"span[class='product-detail product-detail-right']").find_element(By.CSS_SELECTOR,"span[class='product-detail-value']").text
            except:
                Location='N/A'
            try:
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[class='product-detail product-detail-left']").find_element(By.CSS_SELECTOR,"span[class='product-detail-value']").text
            except:
                AuctionDate='For Sale'				
            Auctioneer='bidonequipment'
            Auction_Type = 'For Sale'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Auctioneer,Location,Auction_Type,Img_URL,AuctionDate,URL,imageName])
        try:
            driver.find_element(By.LINK_TEXT,">").click()
            time.sleep(10)
        except:
            pass
            
    if loopNoOfTime==0 or len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'bidonequipment_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'bidonequipment_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]   
    

    
    
    