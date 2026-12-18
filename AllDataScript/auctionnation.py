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
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def auctionnation(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        Auction_Type='For Auction'                    
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"li[ng-if^='item.auction_group_type != auction']").find_element(By.TAG_NAME,"div").text
            print(AuctionDate)
        except:
            try:
                AuctionDate=driver.find_element(By.CSS_SELECTOR,"li[ng-if^='item.auction_group_type != auction']").text
                print(AuctionDate)
            except:           
                AuctionDate='00/00/0000'
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[bind-html-unsafe='item.item_description']").text)+"\""
            print(Description)
        except:
            Description='N/A' 
        try:        
            driver.find_element(By.CSS_SELECTOR,"a[class='locations icon icon-locations']").click()
        except:
            pass        
        time.sleep(2)
        try:
            Location=driver.find_element(By.XPATH,"//div[@class='column small-12']/a").text
            print(Location)            
        except:
            Location='N/A'                       
        return pd.Series([Auction_Type,AuctionDate,Description,Location]) 
    driver.get("https://online.auctionnation.com/items/live:perpage_NjA")
    time.sleep(10)  
    try:
        totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[ui-view='live']").find_element(By.CSS_SELECTOR,"h5[ng-if='pager.total >= 0']").text.split("of")[1].split()[0].strip())
        loopNoOfTime=int(totalNoOfItemsOnSite/60)+1  
    except:             
        loopNoOfTime=0        
    data=[] 
    print(loopNoOfTime)    
    for lo in range(loopNoOfTime):        
        for prod in driver.find_element(By.CSS_SELECTOR,"div[ui-view='live']").find_elements(By.CSS_SELECTOR,"div[ng-repeat='item in items']"):
            Img_URL=prod.find_element(By.CSS_SELECTOR,"a[class='pic']").find_element(By.TAG_NAME,'img').get_attribute('src')
            print(Img_URL)
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='pic']").get_attribute('href'))
            print(URL)
            Lot_No=URL.split('auction/')[1].split('/')[0]              
            try:
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"b[ng-bind-html='::item.title']").text)+"\""
            except:
                try:
                    Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"li[class='trunc-title']").find_element(By.TAG_NAME,'a').text)+"\""  
                except:  
                    Item_Name="N/A"                    
            print(Item_Name)
            Auctioneer='auctionnation'
            if URL !='Available':
                data.append([Img_URL,URL,Lot_No,Item_Name,Auctioneer])
            else:
                pass            
        try:
            driver.find_element(By.CSS_SELECTOR,"div[ui-view='live']").find_element(By.CSS_SELECTOR,"li[class='pagination-next']").click()
            time.sleep(15)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Lot_No','Item_Name','Auctioneer'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Lot_No','Item_Name','Auctioneer'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Auction_Type','AuctionDate','Description','Location']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 