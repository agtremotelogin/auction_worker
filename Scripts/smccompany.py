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
def smccompany(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(7)        
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='tab-pane active']").text)+"\""
            print(Description)
        except:
            Description=''
        try:
            Item_Name="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='tab-pane active']").text)+"\""
            print(Item_Name)
        except:
            Item_Name=''    
        Location=''                        
        return pd.Series([Item_Name,Description,Location])      

    driver.get("https://bid.smccompany.com/Public/")
    time.sleep(5)  
    #driver.find_element(By.CSS_SELECTOR,"button[data-id='AuctionTypeFilter']").click()
    time.sleep(2)
    driver.find_element(By.CSS_SELECTOR,"input[id='txtSearch']").send_keys(keyword) 
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"span[class='input-group-addon searchText iconSearch']").click() 
    time.sleep(10) 
    
    try:            
        totalNoOfItemsOnSite=int(driver.find_element(By.XPATH, "//div[@id='contentHeader']/div[@aria-live='polite']").text.split()[5].strip())
        loopNoOfTime=int(totalNoOfItemsOnSite/100)+1        
    except:
        loopNoOfTime=0    
        
    print("loopNoOfTime",loopNoOfTime)
    data=[]    
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='bg-white border mt-2 px-1 py-3 d-flex  flex-wrap']"):            
            URL=prod.find_element(By.CSS_SELECTOR,"h4[class='Itemlist-Lottitle mt-0']").find_element(By.TAG_NAME,'a').get_attribute('href')
            Lot_No=prod.find_element(By.CSS_SELECTOR,"span[class='linkbuttons']").text.split('-')[1].strip()            
            AuctionDate=prod.find_element(By.XPATH,"//div[@class='align-items-center mb-1']/p[2]/span").text.split(':')[1].strip()           
            print(AuctionDate)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='carousel-inner watchlist-item-wrapper']").find_element(By.TAG_NAME,'img').get_attribute('src')
            except:
                Img_URL='N/A'            
            Auction_Type="For Auction"
            Auctioneer="smccompany"
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([URL,Lot_No,AuctionDate,Auction_Type,Auctioneer,Img_URL,imageName])
        try:
            driver.find_element(By.XPATH,"//div[@id='contentPager']//ul/li[last()]/a").click()
            time.sleep(5)
        except:
            pass                
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['URL','Lot_No','AuctionDate','Auction_Type','Auctioneer','Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['URL','Lot_No','AuctionDate','Auction_Type','Auctioneer','Img_URL','imageName'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'smccompany_'+keyword+'.csv'),index=False)
        #datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Item_Name','Description','Location']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf               
            datadf.to_csv(os.path.join(processeddataFloderpath,'smccompany_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]