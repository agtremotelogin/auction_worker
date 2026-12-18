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
from filterScripts import filterdataframe,removeSpecialChars 
def whauctions(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get("https://www.whauctions.com/#!/search")
    time.sleep(10)
    try:
        driver.find_element_by_css_selector("a[id='CybotCookiebotDialogBodyLevelButtonAccept']").click()
        time.sleep(5)  
    except:
        pass
    driver.find_element_by_name("query").send_keys(keyword)
    time.sleep(5)     
    driver.find_element_by_id("search-submit").click()
    time.sleep(7)
    totalNoOfItemsOnSite=0
    try:
        totalNoOfItemsOnSite=int(driver.find_element_by_id("currentNumberOfItems").text)
    except:
        pass
    #print(totalNoOfItemsOnSite)
    if totalNoOfItemsOnSite==0:
        loopNoOfTime=0
    else:
        loopNoOfTime=int(totalNoOfItemsOnSite/20)+1
    data=[]
    #print(loopNoOfTime)	
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements_by_css_selector("div[class='timedItem col-xs-12undefined']"):
            try:		
                Img_URL=prod.find_element_by_css_selector("img[class='list-item--thumbnail img-responsive']").get_attribute('src')
                #print(Img_URL)
                Lot_No=prod.find_element_by_css_selector("a[id^='itemsDetailsTitleLink']").get_attribute('id').split('Link')[1]
                #print(Lot_No)
                Location=prod.find_element_by_css_selector("img[class='x-flag mini-roundel-flag']").get_attribute('title')
                #print(Location)				
                AuctionDate=prod.find_element_by_css_selector("strong[id^='timeLeft']").text
                #print(AuctionDate)				
                Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("a[id^='itemsDetailsTitleLink']").text)+"\""
                #print(Item_Name)
                URL=prod.find_element_by_css_selector("a[id^='itemsDetailsTitleLink']").get_attribute('href')
                #print(URL)	
                try:		
                    Description="\""+removeSpecialChars(prod.find_element_by_css_selector("p[id^='lotSummary']").text)+"\""
                    #print(Description)
                except:		
                    Description="  "			
                Auction_Type='For Auction'
                Auctioneer="whauctions"
                data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
            except:
                pass			
        try:
            driver.find_element_by_css_selector("a[aria-label='Next']").click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL'])
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:    
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'whauctions_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]    