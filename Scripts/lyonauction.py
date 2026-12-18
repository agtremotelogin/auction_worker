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
def lyonauction(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"div[class='list-group-item']").text.split()[1]
        except:
            AuctionDate='N/A'
        return pd.Series([AuctionDate])    
    driver.get("https://www.lyonauction.com/")
    time.sleep(10)    
    driver.find_element(By.CSS_SELECTOR,"input[name='keywords']").send_keys(keyword)    
    driver.find_element(By.CSS_SELECTOR,"button[class='form__submit']").click()
    time.sleep(10)    
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"h4[class='ui-pnotify-title']").find_element(By.TAG_NAME,'b').text)
    if totalNoOfItemsOnSite==0:
        loopNoOfTime=0
    else:
        loopNoOfTime=int(totalNoOfItemsOnSite/20)+1
    data=[]
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='listing__item pt-sm pb-sm']"):
            Img_URL=prod.find_element(By.CSS_SELECTOR,"a[class='item-photo']").find_element(By.TAG_NAME,"img").get_attribute('src')
            URL=prod.find_element(By.CSS_SELECTOR,"a[class='item-photo']").get_attribute('href')
            try:
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"span[class='properties__address-street']").text.split('-')[1].strip())+"\""
            except:
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"span[class='properties__address-street']").text)+"\""
            Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='properties__intro']").find_elements(By.TAG_NAME,'p')[1].text)+"\""
            Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='properties__intro']").find_elements(By.TAG_NAME,'p')[0].text
            Location=prod.find_element(By.CSS_SELECTOR,"span[class='properties__address-city']").text.split("(")[0]
            Auction_Type='For Auction'
                
            try:
                Lot_No=prod.find_element(By.CSS_SELECTOR,"span[class='properties__address-street']").text.split('-')[0].split('#')[1].strip()
            except:
                Lot_No='N/A'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'       
            data.append([Img_URL,URL,Item_Name,Description,Auctioneer,Location,Auction_Type,Lot_No,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"a[aria-label='Next']").click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Description','Auctioneer','Location','Auction_Type','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Description','Auctioneer','Location','Auction_Type','Lot_No','imageName'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'lyonauction_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf            
            datadf.to_csv(os.path.join(processeddataFloderpath,'lyonauction_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    
    
    