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
def godove(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):   
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(3)
        try:
            Description = "\""+removeSpecialChars(driver.find_element(By.XPATH,"div[class='description-table']").text)+"\""
        except:
            Description = 'N/A'
        return pd.Series([Description]) 
    driver.get('https://www.go-dove.com')
    time.sleep(8)
    try:
        driver.find_element(By.CSS_SELECTOR,"input[id='textSearchInput']").click()
    except:
        pass
    driver.find_element(By.CSS_SELECTOR,"input[id='textSearchInput']").send_keys(keyword)
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"button[id='btnMobileSearch']").click() 
    time.sleep(5)    
    try:
        totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[class='container']").find_element(By.TAG_NAME,"h5").text.split()[0])
        print(totalNoOfItemsOnSite)       
    except:
        totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[class='col-8']").find_element(By.TAG_NAME,"h5").text.split()[0]) 
    print(totalNoOfItemsOnSite)
    if totalNoOfItemsOnSite==0:
        loopNoOfTime=0    
    else:
        loopNoOfTime=int(totalNoOfItemsOnSite/120)+1
    data=[]    
    for lo in range(1):
        WebDriverWait(driver, 30).until(expected_conditions.presence_of_element_located((By.ID, "grid")))
        for prod in driver.find_element(By.ID,'grid').find_elements(By.CSS_SELECTOR,"div[class='card card-shadow card-products']"):
            if len(data)%3==0:
                driver.find_element(By.CSS_SELECTOR,'body').send_keys(Keys.PAGE_DOWN)
                time.sleep(1)
            Lot_No=prod.find_element(By.CSS_SELECTOR,"span[class='text-uppercase']").find_element(By.XPATH,'..').text.split(":")[1].strip()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='card-title']").text)+"\""
            Location=prod.find_element(By.CSS_SELECTOR,"p[name='pAssetLocation']").text
            Auction_Type='For Auction'
            AuctionDateText=""
            AuctionDate=""
            try:
                AuctionDateText=prod.find_element(By.CSS_SELECTOR,"app-ux-timer[class='ng-untouched ng-pristine ng-valid']").text.split('(')[1].strip()
                date_time_str = ' '.join(map(str,AuctionDateText.split(' ')[0:3]))
                print(date_time_str)
                AuctionDateText=""
                try:
                    AuctionDate =datetime.strptime(date_time_str, '%b %d, %Y').strftime('%m/%d/%Y')
                except:	
                    AuctionDate =datetime.strptime(date_time_str, '%B %d, %Y').strftime('%m/%d/%Y')			                
            except:
                AuctionDate=""
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"app-ux-timer[class='ng-untouched ng-pristine ng-valid']").text               
            print(AuctionDate)
            Auctioneer='Allsurplus'
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='card-img-top']").get_attribute('src')
            except:
                Img_URL="N/A"
            URL=prod.find_element(By.CSS_SELECTOR,"a[name='lnkImageAssetDetails']").get_attribute('href')
            print(URL)
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,imageName])            
  
        try:
            print(lo+1)
            if((lo+1)<loopNoOfTime):  
                print("True")            
                driver.get("https://www.go-dove.com/search/filters?isAdvSearch=1&whichForm=item&timing=bySimple&timeType=latest&timingWithin=168&timingWithinUnit=hour&category=&categoryName=&companyName=&model=&makebrand=&year=&ps=120&locationType=state&sf=currentbid&so=desc&pn="+str(lo+2))
                time.sleep(5)
        except:
            pass          
    if loopNoOfTime==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'godove_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf['Description'] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'godove_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]