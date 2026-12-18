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
def bidbarga(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):   
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()	
    driver.get('https://www.barga.ca/open-items')
    time.sleep(15)
    try:
        driver.find_element(By.CSS_SELECTOR,"input[id='AutoComplete']").send_keys(keyword)
        time.sleep(5)
    except:
        driver.find_element(By.XPATH,"//*[@id='AutoComplete']").send_keys(keyword)    
    driver.find_element(By.CSS_SELECTOR,"button[id='button-addon2']").click()
    time.sleep(15)
    try:
        totalnoofitems=int(driver.find_element(By.CSS_SELECTOR, "div[id='searchresultsitemcount']").text.split()[0])        
        loops=int(totalnoofitems/50)+1 
        print(loops)              
    except:
        loops=0
        
    data=[]
    for lo in range(loops):
        #actions = ActionChains(driver)
        time.sleep(2)	
        print(len(driver.find_elements(By.CSS_SELECTOR, "div[class='scroll card mb-3 shadow']")))
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='scroll card mb-3 shadow']"):
            #actions.move_to_element(prod).perform()
            Lot_No=prod.find_element(By.CSS_SELECTOR,"span[class='badge badge-secondary']").text
            print(Lot_No)
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h4[class='card-title']").find_element(By.TAG_NAME, 'a').text)+"\""            	
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR, "div[class='col-sm-4 d-flex justify-content-center align-items-center']").find_element(By.TAG_NAME, 'img').get_attribute('src')
            except:
                Img_URL=''
            URL=prod.find_element(By.CSS_SELECTOR, "h4[class='card-title']").find_element(By.TAG_NAME, 'a').get_attribute('href')
            Location=prod.find_element(By.CSS_SELECTOR, "p[class='card-text mb-0']").find_element(By.TAG_NAME,'small').text	
            AuctionDate=prod.find_element(By.CSS_SELECTOR, "div[style='float:left;']").text	
            Auctioneer='bidbarga'
            Auction_Type='For Auction'
            Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h4[class='card-title']").find_element(By.TAG_NAME, 'a').text)+"\""
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,imageName])
        try:
            driver.find_elements(By.CSS_SELECTOR, "a[class='PG_Next AJH ui-button ui-widget ui-state-default ui-corner-all ui-button-icon-only']").click()
            time.sleep(10)
        except:
            pass            
            
    if loops==0 or len(data)==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:    
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf
            datadf.to_csv(os.path.join(processeddataFloderpath,'bidbarga_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]            