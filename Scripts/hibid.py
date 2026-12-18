import os
import time
import sys
#os.chdir(r'C:\DataExtraction\Allsurpluse')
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
import configparser
config = configparser.RawConfigParser()
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def hibid(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()

    def getdescription(url):
        driver.get(url)
        time.sleep(3)
        try:
            if(driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-secondary']").text=='No thanks'):
                driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-secondary']").click()
        except:
            pass
        #time.sleep(2)	
        Auction_Type="For Auction"	
                 			
        try:
            Auctioneer="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"a[class='lot-company-page-link']").text.strip())+"\""
        except:
            try:
                Auctioneer="\""+removeSpecialChars(driver.find_element(By.XPATH,"//th[contains(text(), 'Auctioneer')]").find_element(By.XPATH,"..").text.replace('Auctioneer',"").strip())+"\""
            except:	
                Auctioneer="" 
        try:
            Location=driver.find_element(By.TAG_NAME,"app-city-state-zip-link").find_element(By.TAG_NAME,"a").text.strip()
        except:
            try:
                Location=driver.find_element(By.XPATH,"//th[contains(text(), 'Location')]").find_element(By.XPATH,"..").text.replace('Location',"").strip()
            except:	
                Location=""
        try:
            AuctionDate=driver.find_element(By.XPATH,"//div[contains(text(), 'Date(s)')]").find_element(By.XPATH,"..").text.split("(s)")[1].split("-")[1].strip()
        except:
            try:
                AuctionDate=driver.find_element(By.XPATH,"//div[contains(text(), 'Date(s)')]").find_element(By.XPATH,"..").text.split("(s)")[1].strip()
            except:	
                AuctionDate=""
        
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"table[class='table table-no-border table-fixed']").text.strip())+"\""
        except:
            try:
                Description="\""+removeSpecialChars(driver.find_element(By.XPATH,"//th[contains(text(), 'Description')]").find_element(By.XPATH,"..").text.replace('Description',"").strip())+"\""
            except:	
                Description=""                       
        return pd.Series([Auction_Type,Auctioneer,Location,AuctionDate,Description])   
    driver.get("https://hibid.com/")
    time.sleep(10)
    try:    
        driver.find_element(By.NAME,"q").send_keys(keyword)
    except:
        driver.find_element(By.CSS_SELECTOR,"div[class='search-form']").find_elements(By.TAG_NAME,'input')[0].send_keys(keyword)    
    time.sleep(5)
    try:    
        driver.find_element(By.CSS_SELECTOR,"button[type='submit']").click()
    except:
        driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-primary search-button ng-star-inserted']").click()
    time.sleep(10)
    if driver.find_elements(By.ID,"lot-list_info"):  
        try:
            totalNoOfItemsOnSite=int(driver.find_element(By.ID,"lot-list_info").text.split('of')[1].split()[0].replace(',',''))
            totalNoOfItemsOnPage=int(driver.find_element(By.ID,"lot-list_info").text.split('to')[1].split('of')[0].strip())
        except:
            totalNoOfItemsOnSite=int(driver.find_element(By.ID,"lot-list_info").text.split('of')[1].split()[0])
            totalNoOfItemsOnPage=int(driver.find_element(By.ID,"lot-list_info").text.split('to')[1].split('of')[0].strip())
        loops=int(totalNoOfItemsOnSite/totalNoOfItemsOnPage)+1
        print(loops)
    else:
        loops=0     
    data=[]
    for loop in range(loops):        
        for item in driver.find_element(By.CSS_SELECTOR,"div[class='lot-tiles md-tiles']").find_elements(By.TAG_NAME,"app-lot-tile"):
            try:
                if(driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-secondary']").text=='No thanks'):
                    driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-secondary']").click()
            except:
                pass    
            Item_Name="\""+removeSpecialChars(item.find_element(By.CSS_SELECTOR,"a[class='lot-number-lead lot-link lot-title-ellipsis lot-preview-link link mb-1 ng-star-inserted']").text)+"\""
            #print(itemname)
            try:
                Img_URL=item.find_element(By.CSS_SELECTOR,"img[class='lot-thumbnail img-fluid']").get_attribute('src')
                #print(imgurl)			
            except:
                Img_URL='Not Available'
            URL=item.find_element(By.CSS_SELECTOR,"a[class='lot-number-lead lot-link lot-title-ellipsis lot-preview-link link mb-1 ng-star-inserted']").get_attribute("href")
            #print(url)
            Lot_No=URL.split('lot/')[1][0:9]
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Item_Name,Img_URL,URL,Lot_No,imageName])
        try:
            driver.find_element(By.LINK_TEXT,"Next").click()            
            print("click")
            time.sleep(5)
            time.sleep(5)            
            try:
                driver.find_element(By.CSS_SELECTOR,"div[class='modal-footer']").find_element(By.TAG_NAME,'button').click()
            except:
                try:
                    if(driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-secondary']").text=='No thanks'):
                        driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-secondary']").click()
                except:
                    pass
        except:
            pass  
        
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Img_URL','URL','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Img_URL','URL','Lot_No','imageName'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'hibid_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Auction_Type','Auctioneer','Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'hibid_'+keyword+'.csv'),index=False)
            driver.close()   
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 