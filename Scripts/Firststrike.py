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
def Firststrike(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        Auction_Type='For Auction'                    
        try:
            auctiondateRaw=driver.find_element(By.CSS_SELECTOR,"li[ng-if='!item.is_live_online && item.end_time > 0 && item.start_time > 0 && (item.end_time - (current_time + item.time_offset)) > 0']").text.split('\n')[1].split('at')[0].split(',')[1:]
            #print(auctiondateRaw)
            date_time_str =  ' '.join(map(str,auctiondateRaw)).strip()
            #print("date_time_str",date_time_str)            
            try:			
                AuctionDate =datetime.strptime(date_time_str, '%B %d %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate =datetime.strptime(date_time_str, '%b %d %Y').strftime('%m/%d/%Y')			
            #print("AuctionDate",AuctionDate)
        except:
            AuctionDate='N/A'
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[bind-html-unsafe='item.item_description']").text)+"\""
            print(Description)
        except:
            Description='N/A'
        try:            
            driver.find_element(By.CSS_SELECTOR,"a[class='locations icon icon-locations']").click()
            time.sleep(2)
        except:
            pass        
        try:
            Location=driver.find_element(By.XPATH,"""/html/body/div[2]/ui-view/div/div[4]/div/div/div/div/a""").text
            print(Location)            
        except:
            Location='N/A'                       
        return pd.Series([Auction_Type,AuctionDate,Description,Location]) 
    driver.get("https://www.1ststrike.com/")
    time.sleep(10)  
    driver.find_element(By.CSS_SELECTOR,"input[placeholder='Search by keyword or item number...']").send_keys(keyword)
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"button[class='button']").click()
    time.sleep(10)
    time.sleep(5)      
    if driver.find_element(By.CSS_SELECTOR,"div[ui-view='live']").find_elements(By.CSS_SELECTOR,"div[ng-if='pager.total <= 0']"):
        totalNoOfItemsOnSite=0
        loopNoOfTime=0
    else:
        try:
            totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[ui-view='live']").find_element(By.CSS_SELECTOR,"h5[ng-if='pager.total >= 0']").text.split("of")[1].split()[0].strip())
            loopNoOfTime=int(totalNoOfItemsOnSite/24)+1  
        except:   
            totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[ui-view='live']").find_element(By.CSS_SELECTOR,"h5[ng-if='pager.total >= 0']").text.strip().split()[0])
            print(totalNoOfItemsOnSite)
            loopNoOfTime=int(totalNoOfItemsOnSite/24)+1          
    data=[] 
    #print(loopNoOfTime)    
    for lo in range(loopNoOfTime):        
        for prod in driver.find_element(By.CSS_SELECTOR,"div[ui-view='live']").find_elements(By.CSS_SELECTOR,"div[ng-repeat='item in items']"):
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[ng-if='::!item.google_videos']").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL='N/A' 
            try:                
                URL=prod.find_element(By.CSS_SELECTOR,"a[ng-if='::!config.hide_pictures']").get_attribute('href')
                print(URL)
            except:
                pass            
            try:
                Lot_No=prod.find_element(By.CSS_SELECTOR,"div[class='top-header']").text
                print(Lot_No)
            except:
                Lot_No=''            
            time.sleep(1)
            Item_Name=''            
            try:
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"b[ng-bind-html='::item.title']").text)+"\""
            except:
                try:
                    Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"li[class='trunc-title']").find_element(By.TAG_NAME,'a').text)+"\""  
                except:  
                    Item_Name="N/A"                    
            print(Item_Name)
            Auctioneer='1ststrike'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Img_URL,URL,Lot_No,Item_Name,Auctioneer,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"div[ui-view='live']").find_element(By.CSS_SELECTOR,"li[class='pagination-next']").click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Lot_No','Item_Name','Auctioneer','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Lot_No','Item_Name','Auctioneer','imageName'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'firststrike_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Auction_Type','AuctionDate','Description','Location']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'firststrike_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 