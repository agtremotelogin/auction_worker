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
def truenorthhdd(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"div[class='text-center pb1']").find_element(By.CSS_SELECTOR,"div[class='h6']").text
        except:
            Location='N/A'
        print(Location)
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"span[id='sc_lblPrice']").text
        except:
            AuctionDate ="For Sale"  
        
        try:
            Description=driver.find_element(By.XPATH,"div[itemprop='description']").text
        except:
            Description ='N/A'  			  
        return pd.Series([Location,AuctionDate,Description])    
    
    driver.get("https://www.truenorthhdd.com/")
    time.sleep(5)
    try:
        driver.find_element(By.CSS_SELECTOR,"a[id='hs-eu-confirmation-button']").click()
    except:
        try:
            driver.find_element(By.XPATH,"//a[contains(text(),'Accept')]").click()
        except:
            driver.find_element(By.XPATH,"//a[contains(text(),'Decline')]").click()    
        
    driver.find_element(By.CSS_SELECTOR,"input[id='asc_q']").send_keys(keyword)
    time.sleep(2)  			
    time.sleep(2)     
    driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-default s-btn']").click()
    time.sleep(5)
    try:
        totalNoOfItemsOnSite=int(driver.find_element(By.XPATH,"//div[@class='row mb1']/div[1]").text.split('of')[1].split()[0].strip())
        loopNoOfTime=int(totalNoOfItemsOnSite/24)+1
        print(loopNoOfTime)
    except:
        loopNoOfTime=0    
       
    data=[]
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='col-xs-12 col-sm-6 col-md-4 product-results-grid-container']"):
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h6[class='line-clamp-2']").find_element(By.TAG_NAME,'a').text)+"\""
            #print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='img-responsive center-block lazy']").get_attribute('src')
                #print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.CSS_SELECTOR,"h6[class='line-clamp-2']").find_element(By.TAG_NAME,'a').get_attribute('href')
            #print(URL)
            Auctioneer='truenorthhdd'
            Auction_Type = 'For Sale'
            Lot_No=URL[-8:]
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Item_Name,Auctioneer,Auction_Type,Img_URL,URL,Lot_No,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"li[class='pagination-next']").find_element(By.TAG_NAME,'a').click()
            time.sleep(10)
        except:
            pass
            
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','Img_URL','URL','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','Img_URL','URL','Lot_No','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'truenorthhdd_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'truenorthhdd_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]   
    

    
    
    