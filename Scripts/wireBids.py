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
def wireBids(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF): 
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()  
    def GetDetailsOfItem(URL):
        try:
            driver.get(URL)
            WebDriverWait(driver, 30).until(expected_conditions.presence_of_element_located((By.ID, "lot-single")))
            return "\""+removeSpecialChars(driver.find_element(By.ID,"1tab").text)+"\""
        except:
            return 'N/A'    
    
    driver.get("https://www.wirebids.com")
    
    time.sleep(7) 
    driver.find_element(By.CSS_SELECTOR,"input[id='search-input']").send_keys(keyword) 
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-secondary search-button']").click() 
    time.sleep(10)       
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"span[class='col-xs-12 col-md-4 col-lg-6 no-padding page-description']").text.split()[0])
    loopNoOfTime=int(totalNoOfItemsOnSite/50)+1
    data=[]
    for lo in range(loopNoOfTime):
        for item in driver.find_elements(By.CSS_SELECTOR,"div[id^='lot_']"):
            try:
                Item_Name="\""+removeSpecialChars(item.find_element(By.CSS_SELECTOR,"a[class='col-xs-12 no-padding lot-title text-xs-left']").text.split(':')[1])+"\""
            except:
                Item_Name="\""+removeSpecialChars(item.find_element(By.CSS_SELECTOR,"a[class='col-xs-12 no-padding lot-title text-xs-left']").text)+"\""
            URL=item.find_element(By.CSS_SELECTOR,"a[class='col-xs-12 no-padding lot-title text-xs-left']").get_attribute('href')
            try:
                Lot_No=item.find_element(By.CSS_SELECTOR,"a[class='col-xs-12 no-padding lot-title text-xs-left']").text.split('#')[1].split(":")[0]
            except:                
                Lot_No=item.find_element(By.CSS_SELECTOR,"a[class='col-xs-12 no-padding lot-title text-xs-left']").text.split()[1]
            Img_URL=item.find_element(By.CSS_SELECTOR,"img[class='lot-img']").get_attribute("src")
            Auctioneer=item.find_element(By.CSS_SELECTOR,"a[class='col-xs-12 no-padding lot-seller text-xs-left col-md-6']").text.split("BY")[1].strip()
            Location=item.find_element(By.CSS_SELECTOR,"span[class='address-box']").text
            AuctionDateText=item.find_element(By.CSS_SELECTOR,"span[class='bid-ends-date']").text.split('@')[0].strip().split(', ')[1:]
            Day = ''.join(filter(lambda i: i.isdigit(), str(AuctionDateText)))
            dt=datetime.today()
            Month=str(AuctionDateText).strip().split("'")[1].split()[0]
            auctiondateRow = str(Month) +' ' +  str(Day)+' ' +str(dt.year)
            try:
                AuctionDate = datetime.strptime(auctiondateRow, '%B %d %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate = datetime.strptime(auctiondateRow, '%b %d %Y').strftime('%m/%d/%Y')
                print ("The date is", AuctionDate)				
            Auction_Type='For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Item_Name,URL,Lot_No,Img_URL,Auctioneer,Location,AuctionDate,Auction_Type,imageName])
        try:
            
            driver.get("https://www.wirebids.com/marketplace?page="+str(lo+2)+"&per_page=50&search=&type=0&status=2&featured=0&latest=0&sort_by=newest#lots-filter")
            time.sleep(3)
        except:
            pass    
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','URL','Lot_No','Img_URL','Auctioneer','Location','AuctionDate','Auction_Type','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','URL','Lot_No','Img_URL','Auctioneer','Location','AuctionDate','Auction_Type','imageName'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'wirebids_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf['Description'] = datadf.apply(lambda row:GetDetailsOfItem(row['URL']) , axis = 1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'wirebids_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]   
    