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
def labx(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(5)        
        try:
            Description ="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"iframe[class='product-detail-description']").text)+"\""
            print(Description)
        except:
            Description=''
        
        Lot_No=URL[-7:]
        print(Lot_No)
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"div[class='seller']").find_element(By.TAG_NAME,'p').text
            print(Location)
        except:
            Location=''        
        AuctionDate=''
        try:        
            Auctioneer=driver.find_element(By.CSS_SELECTOR,"div[class='seller']").find_element(By.TAG_NAME,'a').text
        except:
            Auctioneer='labx'        
        return pd.Series([Description,Location,AuctionDate,Auctioneer])
    driver.get("https://www.labx.com/search?sw=")
    time.sleep(10)
    try:
        driver.find_element(By.CSS_SELECTOR,"button[class='cookie__button']").click()
    except:
        pass
    driver.find_element(By.CSS_SELECTOR,"input[id='search--sw']").send_keys(keyword,Keys.ENTER) 
    time.sleep(5)
    #try:
      #  driver.find_element(By.XPATH,"//*[@id='catalog']/div/div/div[3]/div/div[1]/div[2]/div/select/option[4]").click()
    #except:
     #   pass    
    try:
        loopNoOfTime=int(driver.find_element(By.CSS_SELECTOR,"h2[class='title h1-clone forSaleTitle']").text.split()[5].strip())
        print(loopNoOfTime)
        loops = int(loopNoOfTime/24)+1 
    except:
        loops=0    
    data=[]
       
    for lo in range(loops):        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='product-card']"):
            Img_URL=prod.find_element(By.XPATH,"//div[@class='card-img-top']/a/img").get_attribute('src')
            print(Img_URL)
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='card-img-top']").find_element(By.TAG_NAME,"a").get_attribute('href')
            print(URL)                
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"a[class='card-title']").text)+"\""
            print(Item_Name)            
            Auction_Type="For Sale"
            Lot_No=URL[-13:]
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Img_URL,URL,Item_Name,Auction_Type,Lot_No,imageName])
        try:
            driver.find_element(By.LINK_TEXT,">").click()
            time.sleep(5)
        except:
            pass        
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Lot_No','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'labx_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','Location','AuctionDate','Auctioneer']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf           
            datadf.to_csv(os.path.join(processeddataFloderpath,'labx_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    