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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def btmIndustrial(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF): 
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    driver.get("https://auctions.btmindustrial.com/search.aspx")    
    driver.find_element(By.ID, 'txtSearch').send_keys(keyword)
    time.sleep(5)
    driver.find_element(By.CLASS_NAME, 'searchbutton').click()
    time.sleep(10)
    driver.find_element(By.ID, 'aUpcoming').click()
    time.sleep(5)
    try:
        totalNoOfItemsOnSite = int(driver.find_element(By.ID, 'totalItemCount').text.strip())
        loopNoOfTime=int(totalNoOfItemsOnSite / 100) + 1
        print(loopNoOfTime)
    except:
        loopNoOfTime=0
    data = []
    for lo in range(loopNoOfTime):
        actions = ActionChains(driver)
        time.sleep(5)        
        for prod in driver.find_element(By.CSS_SELECTOR,"div[class='itemslisting']").find_elements(By.CSS_SELECTOR,"div[class='row']"):
            Img_URL = prod.find_element(By.CSS_SELECTOR,"img[class='thumbnail']").get_attribute('src')
            try:
                Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"span[class='title']").text)+"\""
            except:
                Item_Name='N/A'            
            Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"span[class='title']").text)+"\""
            URL = prod.find_element(By.CSS_SELECTOR,"span[class='heading']").find_element(By.TAG_NAME,"a").get_attribute('href')
            Lot_No = prod.find_element(By.CLASS_NAME, 'lotnum').text
            Location = prod.find_element(By.CSS_SELECTOR,"div[class='location']").text
            Auctioneer = prod.find_element(By.CLASS_NAME, 'auctioneer').text
            AuctionDate = prod.find_element(By.CLASS_NAME, 'datetimeDetails').text
            Auction_Type = "For Auction"
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No, Item_Name, Description,  Location, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"span[class='pagingbar_next']").find_element(By.TAG_NAME,"a").click()
            time.sleep(5)
        except:
            pass
    if len(data)==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'btmindustrial_'+keyword+'.csv'),index=False)        
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]        
            FinalInsertedCount=datadf    
            FinalInsertedCountDF=datadf		   
            datadf.to_csv(os.path.join(processeddataFloderpath,'btmindustrial_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 