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
def equipnet(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)        
        Auction_Type='For Auction'            
        try:            
            AuctionDate=driver.find_element(By.XPATH,"//h6[contains(text(), 'Start Date:')]").find_element(By.XPATH,"..").text.split('\n')[1]			
        except:
            AuctionDate='N/A'        
        try:
            Location=driver.find_element(By.XPATH,"//h6[contains(text(), 'Location:')]").find_element(By.XPATH,"..").text.split('\n')[1]    
        except:
            Location='N/A'        
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id^='asset_description']").text)+"\""
        except:
            Description='N/A'                
        return pd.Series([Auction_Type,AuctionDate,Location,Description])    
    driver.get("https://www.equipnet.com/auctions/")
    time.sleep(10)
    try:
        driver.find_element(By.CSS_SELECTOR,"button[class='optanon-allow-all accept-cookies-button']").click()   
    except:
        pass  
    time.sleep(2)         
    driver.find_element(By.XPATH,'//*[@id="narrow-auctions"]/div/form/div/input[2]').send_keys(keyword)
    time.sleep(2)    
    driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-category-search']").click()
    time.sleep(5)
    loopNoOfTime=''
    try:
        totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"h1[class='list-view-heading']").text.split('found')[1].split()[0])
        loopNoOfTime=int(totalNoOfItemsOnSite/50)+1
    except:
        loopNoOfTime=0
    print(loopNoOfTime)        
    data=[]
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements(By.CSS_SELECTOR,"article[class='card card-product']"):
            Img_URL=prod.find_element(By.CSS_SELECTOR,"aside[class='col-sm-3']").find_element(By.TAG_NAME,'img').get_attribute('src')
            URL=prod.find_element(By.CSS_SELECTOR,"aside[class='col-sm-3']").find_element(By.TAG_NAME,'a').get_attribute('href')
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h6[class='title listing-title-padding']").text)+"\""
            Auctioneer = 'Equipnet'
            Lot_No=URL[-7:-1]
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Img_URL,URL,Item_Name,Auctioneer,Lot_No,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"a[class='pager-next-page']").click()
            time.sleep(5)    
        except:
            pass 
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auctioneer','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auctioneer','Lot_No','imageName'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'equipnet_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Auction_Type','AuctionDate','Location','Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf           
            datadf.to_csv(os.path.join(processeddataFloderpath,'equipnet_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]
        
        