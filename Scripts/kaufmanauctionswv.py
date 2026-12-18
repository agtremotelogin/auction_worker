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
def kaufmanauctionswv(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):   
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        try:
            Lot_No=driver.find_element(By.CSS_SELECTOR,"div[class='lotNumber']").text.split('Lot Number:')[1].strip()
            print(Lot_No)
        except:
            try:		
                Lot_No=driver.find_element(By.CSS_SELECTOR,"div[class='lotNumber']").text
                print(Lot_No)
            except:	
                Lot_No=	'N/A'		
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='content ins_cnt description-info-content']").text.split('\n')[0])+"\""
            print(Description)
        except:
            try:		
                Description="\""+removeSpecialChars(driver.find_element(By.XPATH,"//*[@id='lot-details-desc-info']/section/div/p").text)+"\""
                #print(Description)
            except:	
                Description='N/A'
        
        time.sleep(2)
        try:            
            driver.find_element(By.XPATH,"//a[contains(text(), 'Item Location')]").click()        
            time.sleep(2)
        except:
            pass        
        try:
            Location=driver.find_element(By.XPATH,"//div[@class='tab-pane active']/div[@class='tab-content']/div").text.strip()
            print(Location)
        except:
            try:		
                Location=driver.find_element(By.CSS_SELECTOR,"p[class='mb-0 handCursor']").text.strip()
            except:		
                Location='N/A'       			
        try:
            AuctionDate = driver.find_element(By.CSS_SELECTOR,"div[class='endTime']").text.split('End Time:')[1].split()[0].strip()
            print(AuctionDate)
        except:
            AuctionDate=''        
        return pd.Series([Lot_No,Location,AuctionDate,Description])
    driver.get('https://www.kaufmanauctionswv.com/search/lots/all-sales/ending-soon/all-categories/all-locations')
    time.sleep(10)
    try:
        driver.find_element(By.CSS_SELECTOR,"button[class='ctct-popup-close js-popup-close']").click()            
    except:
        pass  
    time.sleep(2)
    try:    
        driver.find_element(By.XPATH,'//*[@id="search-filter-form"]/section[2]/div/input').send_keys(keyword)
        time.sleep(5)
    except:
        driver.find_element(By.CSS_SELECTOR,"input[aria-label='Search keyword']").send_keys(keyword)
        
    driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-primary col-12 rounded-0']").click()
    time.sleep(10)    
    totalnoofitemsonsite=int(driver.find_element(By.CSS_SELECTOR,"p[class='small mb-1']").text.split()[0])    
    if totalnoofitemsonsite==0:
        loops=0            
    else:
        loops=int(totalnoofitemsonsite/48)+1
    print(loops)        
    data=[]      
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='card lot-tile  ']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"a[class='card-title']").find_element(By.TAG_NAME,'h3').text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='card-img-top']").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='card-body']").find_element(By.TAG_NAME,'a').get_attribute('href')
            print(URL)
            Lot_No=URL.split('lot/')[1][0:6]
            Auctioneer='kaufmanauctionswv'
            Auction_Type = 'For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Auctioneer,Auction_Type,Img_URL,URL,imageName])
        try:
            actions = ActionChains(driver)
            actions.move_to_element(driver.find_element(By.LINK_TEXT,str(lo+2))).perform()
            driver.find_element(By.LINK_TEXT,str(lo+2)).click()
            time.sleep(10)
        except:
            pass            
    if len(data)==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'kaufmanauctionswv_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'kaufmanauctionswv_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]            