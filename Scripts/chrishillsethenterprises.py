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
def chrishillsethenterprises(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):   
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_element(By.XPATH,"//strong[contains(text(), 'Location:')]").find_element(By.XPATH,'..').text.strip()
        except:
            try:
                Location=driver.find_element(By.CSS_SELECTOR,"div[id='tab_auction_description']").find_element(By.TAG_NAME,'p').text.split('Location:')[1]
            except:
                try:
                    Location=driver.find_element(By.CSS_SELECTOR,"div[id='tab_auction_description']").text.split('Location:')[1]
                except:
                    Location='N/A'
        print(Location)
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"p[class='price ttu mt6']").text
        except:
            AuctionDate ="For Sale"   
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='tab_auction_description']").find_element(By.TAG_NAME,'p').text)+"\""
        except:
            try:
                Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='tab_auction_description']").find_elements(By.TAG_NAME,'p')[1].text)+"\""
            except:
                try:
                    Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='tab_auction_description']").text)+"\""
                except:
                    Description =""            			
        return pd.Series([Location,AuctionDate,Description])    
    
    driver.get("https://www.chrishillsethenterprises.com/buy-equipment/current-inventory")
    time.sleep(5) 		
    driver.find_element(By.CSS_SELECTOR,"input[name='keywords']").send_keys(keyword)
    time.sleep(2)  			
    time.sleep(2)     
    driver.find_element(By.CSS_SELECTOR,"button[class='btn-u btn-block']").click()
    time.sleep(5)
    try:
        totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[class='alert alert-info results-number']").text.split()[0].strip())
        loopNoOfTime=int(totalNoOfItemsOnSite/48)+1
        print(totalNoOfItemsOnSite)
        print(loopNoOfTime)
    except:
        loopNoOfTime=0  
    
    data=[]
    for lo in range(1):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='col-lg-4 col-md-6 col-sm-6 col-xs-12']"):
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='callout-card-content equal-height-column']").find_element(By.TAG_NAME,'a').text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='lazyOwl img-responsive ls-is-cached lazyloaded']").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='callout-card-content equal-height-column']").find_element(By.TAG_NAME,'a').get_attribute('href')
            print(URL)
            try:
                Lot_No = prod.find_element(By.CSS_SELECTOR,"div[class='callout-card-content equal-height-column']").find_element(By.TAG_NAME,'a').get_attribute('href').split('item/')[1].strip()
                print("Lot_No1",Lot_No)
            except:				
                Lot_No ="N/A" 			
            Auctioneer='chrishillsethenterprises'
            Auction_Type = 'For Sale'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Auctioneer,Auction_Type,Img_URL,URL,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"a[title='Next page']").click()
            time.sleep(10)
        except:
            pass
            
    if loopNoOfTime==0 or len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'chrishillsethenterprises_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'chrishillsethenterprises_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]   
    

    
    
    