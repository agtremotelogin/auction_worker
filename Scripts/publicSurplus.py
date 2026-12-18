import os
import time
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
import sys
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def publicSurplus(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window() 	
    driver.get("https://www.publicsurplus.com/sms/browse/search")
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[id='keyword']").send_keys(keyword)
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[name='search']").click()
    time.sleep(10)     
    data = []
    loopNoOfTime=True
    while loopNoOfTime:
         if driver.find_element(By.XPATH, "//div[2]/table/tbody/tr/td").text.strip()=='No auctions found':
            pass
         else:
            for prod in driver.find_element(By.XPATH, "//*[@class='tabCurr']/tbody").find_elements(By.TAG_NAME,'tr'):
                Lot_No = prod.find_elements(By.TAG_NAME,'td')[0].text
                try:
                    Img_URL=prod.find_elements(By.TAG_NAME,'td')[2].find_element(By.TAG_NAME,'img').get_attribute('src')  
                except: 
                    Img_URL="N/A"
                Auction_Type = 'For Auction'
                Item_Name = "\""+removeSpecialChars(prod.find_elements(By.TAG_NAME,'td')[1].text)+"\""
                Description = "\""+removeSpecialChars(prod.find_elements(By.TAG_NAME,'td')[1].text)+"\""			
                URL = prod.find_elements(By.TAG_NAME,'td')[1].find_element(By.TAG_NAME,'a').get_attribute('href')
                Location = prod.find_elements(By.TAG_NAME,'td')[3].text
                AuctionDate = prod.find_elements(By.TAG_NAME,'td')[4].text
                Auctioneer = "publicsurplus"
                try:
                    imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
                except:
                    imageName='Not available'
                data.append([Lot_No, Item_Name, Description, Location, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL,imageName])                
         try:
             driver.find_element(By.LINK_TEXT,'Next ›').click()
             time.sleep(5)
         except:
             loopNoOfTime=False
    if len(data)==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No','Item_Name','Description','Location','Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame= pd.DataFrame(data, columns=['Lot_No','Item_Name','Description','Location','Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:    
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf         
            datadf.to_csv(os.path.join(processeddataFloderpath,'publicsurplus_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
