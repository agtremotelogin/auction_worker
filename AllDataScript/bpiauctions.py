import os
import time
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
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def bpiauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"p[id='sale-info__content--description']").text)+"\""
            print(Description)
        except:
            try:
                Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='itemDescription']").text.strip())+"\""
                print(Description)
            except:		
                Description="N/A"
        try:
            time.sleep(2)
            driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-sm btn-info btn-block']").click()
        except:
            pass	
        time.sleep(1)
        try:
            AuctionDate= driver.find_element(By.CSS_SELECTOR,'//*[@id="sale-info__content--auction-dates"]/text()[2]').text.strip()            
        except:
            AuctionDate=""        
        try:
            Location= driver.find_element(By.CSS_SELECTOR,'dd[id="sale-info__content--address"]').text.strip()
            print("Location",Location)
        except:
            Location=" "
        if(Location ==" "):
            try:
                Location=driver.find_element(By.CSS_SELECTOR,"div[id='itemDescription']").text.split('Location:')[1].split(' ')[0].strip()
                print(Location)
            except:		
                Location="N/A"
        		
        return pd.Series([AuctionDate,Description,Location])		
    driver.get("https://www.bpiauctions.com/auctions/#!/search?query=")
    time.sleep(10)
    time.sleep(10)               
    totalNoOfItemsOnSite=int(driver.find_element(By.ID,"currentNumberOfItems").text)
    print(totalNoOfItemsOnSite)
    if totalNoOfItemsOnSite==0:
        loopNoOfTime=0
    else:
        loopNoOfTime=int(totalNoOfItemsOnSite/50)+1
    data=[]
   	
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='grid-item grid-container--item thumbnail timedItemundefined']"):
            try:		
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='grid-item--thumbnail']").get_attribute('src')
                print(Img_URL)                
                try:
                    Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"a[id^='itemsDetailsTitleLink']").text)+"\""
                except:
                    try:
                        Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='grid-content--info grid-item--grow grid-item--no-shrink']").find_element(By.TAG_NAME,'a').text)+"\""
                    except:       
                        Item_Name="N/A"
           
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[id^='itemsDetailsTitleLink']").get_attribute('href'))
                Lot_No=URL.split('listings/')[1]			
                Auction_Type="For Auction"
                Auctioneer="bpiauctions"
                if URL !='Available':   
                    data.append([Lot_No,Item_Name,Auction_Type,Auctioneer,URL,Img_URL])
                else:
                    pass                
            except:
                pass			
        try:
            driver.find_element(By.CSS_SELECTOR,"a[aria-label='Next']").click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Auctioneer','URL','Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Auctioneer','URL','Img_URL'])        
        if len(datadf)==0:
            driver.close()
        else:   
            datadf[['AuctionDate','Description','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']] 	
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 