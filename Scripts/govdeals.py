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
def govdeals(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()     
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Description ="\""+removeSpecialChars(driver.find_element(By.XPATH,'//*[@id="container_mst"]/div[3]/div/table[1]/tbody/tr[2]/td').text)+"\""
            print(Description)
        except:
            Description=''
        return pd.Series([Description])
        
    driver.get("https://www.govdeals.com")
    time.sleep(5)
    try:
        driver.find_element(By.CSS_SELECTOR,"div[id='interactive-close-button']").click()
    except:
        pass
    driver.find_element(By.CSS_SELECTOR,"input[class='form-control']").send_keys(keyword)
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-custom text-light']").click() 
    time.sleep(5)     
    try:            
        totalNoOfItemsOnSite=int(driver.find_element(By.ID, "pagination_2").text.split("of")[1].strip())
        loopNoOfTime=int(totalNoOfItemsOnSite/50)+1
    except:
        totalNoOfItemsOnSite=0
        loopNoOfTime=0        
    print("loopNoOfTime",loopNoOfTime)
    data=[]    
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[id='boxx_row']"):
            Img_URL=prod.find_element(By.ID,"result_col_1").find_element(By.TAG_NAME,'img').get_attribute('src')
            Item_Name="\""+removeSpecialChars(prod.find_element(By.ID,"result_col_2").find_element(By.TAG_NAME,'a').text)+"\""
            URL=prod.find_element(By.ID,"result_col_2").find_element(By.TAG_NAME,'a').get_attribute('href')
            Location=prod.find_element(By.ID,"result_col_3").text.strip()
            AuctionDate=prod.find_element(By.ID,"result_col_4").text.strip()
            Lot_No=prod.find_element(By.CLASS_NAME,"small").text.strip()
            Auction_Type=''
            Auctioneer='govdeals'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name, Location, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL,imageName])        
        try:
            driver.find_elements(By.XPATH,"//a[contains(text(), '>>')]")[0].click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])      
        datadf.to_csv(os.path.join(rawdataFloderpath,'govdeals_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf['Description'] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf              
            datadf.to_csv(os.path.join(processeddataFloderpath,'govdeals_'+keyword+'.csv'),index=False)
            driver.close()        
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    
    
   