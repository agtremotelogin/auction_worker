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
def biddergy(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)        
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='auction-description']").text)+"\""
            print(Description)
        except:
            Description=''
        try:
            Location=driver.find_elements("p[class='title-display']")[0].text
            print(Location)
        except:
            Location='N/A'                        
        return pd.Series([Description,Location])        
        
    driver.get("https://www.biddergy.com/upcomingauctions")
    time.sleep(5)    
    driver.find_element(By.ID,"FullTextQuery1").send_keys(keyword)    
    driver.find_element(By.CSS_SELECTOR,"button[type='submit']").click()
    time.sleep(5)    
    searchurl=driver.current_url    
    data=[]
    loopNoOfTime=True
    count=0
    while loopNoOfTime:
        driver.get(searchurl+'&page='+str(count))
        time.sleep(5)
        if driver.find_elements(By.CSS_SELECTOR,"section[class='listing-row']"):            
            count+=1
            for prod in driver.find_elements(By.CSS_SELECTOR,"section[class='listing-row']"):
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h1[class='title inlinebidding']").find_element(By.TAG_NAME,'a').text)+"\""
                URL=prod.find_element(By.CSS_SELECTOR,"h1[class='title inlinebidding']").find_element(By.TAG_NAME,'a').get_attribute('href')
                Lot_No=prod.find_element(By.CSS_SELECTOR,"h1[class='title inlinebidding']").find_element(By.TAG_NAME,'a').text.split('-')[0].split()[1].strip()            
                try:
                    AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[data-epoch='starting']").text           
                    print(AuctionDate)
                except:
                    AuctionDate='00/00/0000'                
                try:
                    Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='col-xs-12 col-sm-3 col-lg-2 img-container']").find_element(By.TAG_NAME,'img').get_attribute('src')
                except:
                    Img_URL='N/A'            
                Auction_Type="For Auction"
                Auctioneer="biddergy"
                try:
                    imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
                except:
                    imageName='Not available'
                data.append([Item_Name,URL,Lot_No,AuctionDate,Auction_Type,Auctioneer,Img_URL,imageName])
            try:
                driver.find_element(By.XPATH,"//ul[@class='pagination']/li[last()]/a").click()
                time.sleep(5)
            except:
                pass                
        else:
            loopNoOfTime=False            
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','URL','Lot_No','AuctionDate','Auction_Type','Auctioneer','Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','URL','Lot_No','AuctionDate','Auction_Type','Auctioneer','Img_URL','imageName'])      
        datadf.to_csv(os.path.join(rawdataFloderpath,'biddergy_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','Location']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf            
            datadf.to_csv(os.path.join(processeddataFloderpath,'biddergy_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
        

    