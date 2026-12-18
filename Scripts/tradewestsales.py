import os
import time
import sys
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
def tradewestsales(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)       	
                
       	try:
            Location=driver.find_element(By.CSS_SELECTOR,"p[class='show-info__location']").text
            print(Location)
        except:
            Location='N/A'
                  
        AuctionDate=''	                       
        return pd.Series([Location,AuctionDate])	
        
    driver.get("https://www.tradewestsales.com/listings")
    time.sleep(15)
    driver.find_element(By.CSS_SELECTOR,"input[name='q']").send_keys(keyword) 
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"button[type='submit']").click() 
    time.sleep(10)         
    try:        
        loops=int(driver.find_element(By.XPATH,"//div[@class='pagination justify-content-center notranslate']/ul[@class='d-flex']/li[last()-2]/a").text)             
    except:      
        loops=0    
    print(loops)            
    data=[]    
    for lo in range(loops):       
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='listing machinery-item product-item w-100 d-flex flex-column']"):            
            Item_Name= "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h4[class='title text-uppercase font-weight-bold']").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"a[class='listing-img__wrapper']").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.CSS_SELECTOR,"h4[class='title text-uppercase font-weight-bold']").find_element(By.TAG_NAME,'a').get_attribute('href')
            print(URL)           
            Auctioneer='tradewestsales'
            Auction_Type='For Sale'
            try:
                Description= "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='listing-info__description m-0']").text)+"\""
                print(Description)
            except:
                Description='N/A'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available' 
            data.append([Description,Item_Name,Auctioneer,Auction_Type,Img_URL,URL,Lot_No,imageName])
        try:
            driver.find_element(By.XPATH,"//ul[@class='d-flex']/li[last()-1]/a").click()
            time.sleep(10)
        except:
            pass            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Description','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Description','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','Lot_No','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'tradewestsales_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf	           
            datadf.to_csv(os.path.join(processeddataFloderpath,'tradewestsales_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]        