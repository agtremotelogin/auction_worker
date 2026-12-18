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
def surplusrecord(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    
    driver.get("https://surplusrecord.com/")
    time.sleep(10)    
    driver.find_element(By.CSS_SELECTOR,"input[id='search']").send_keys(keyword,Keys.ENTER) 
    time.sleep(5)      
    try:
        loopNoOfTime=int(driver.find_element(By.CSS_SELECTOR,"div[id='results-count']").find_element(By.CSS_SELECTOR,"span[id='result-row-count']").text.strip())        
        loops = int(loopNoOfTime/100)+1
        print(loops)        
    except:
        loops=0    
    data=[]
       
    for lo in range(loops):        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[itemprop='itemListElement']"):
            try: 
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='listing-photo listing-photo-error']").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL='N/A'            
            URL=prod.find_element(By.CSS_SELECTOR,"h3[class='listing-title']").find_element(By.TAG_NAME,"a").get_attribute('href')
            print(URL)
            Lot_No=URL[-7:-1]
            print(Lot_No)            
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='listing-title']").find_element(By.TAG_NAME,"a").text)+"\""
            print(Item_Name)            
            Auction_Type="For Sale"
            try:        
                Auctioneer=driver.find_element(By.CSS_SELECTOR,"div[class='listing-data listing-data-seller']").find_element(By.TAG_NAME,'span').text
            except:
                Auctioneer='surplusrecord'
            try:
                Location=driver.find_element(By.CSS_SELECTOR,"div[class='listing-data listing-location']").find_element(By.CSS_SELECTOR,"span[class='listing-value']").text
                print(Location)
            except:
                try:
                    Location=driver.find_element(By.XPATH,"//div[@class='listing-data listing-location']/span[2]").text
                    print(Location)
                except:                    
                    Location=''
            try:
                Description ="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='listing-spec']").text)+"\""
                print(Description)
            except:
                Description=''
            AuctionDate=''
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'         
            data.append([Img_URL,URL,Lot_No,Item_Name,Auction_Type,Auctioneer,Location,Description,AuctionDate,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"a[class='next page-numbers']").click()
            time.sleep(5)
        except:
            pass        
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Lot_No','Item_Name','Auction_Type','Auctioneer','Location','Description','AuctionDate','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Lot_No','Item_Name','Auction_Type','Auctioneer','Location','Description','AuctionDate','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'surplusrecord_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:            
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf           
            datadf.to_csv(os.path.join(processeddataFloderpath,'surplusrecord_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    