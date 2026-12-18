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
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def auctionGuy(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    driver.get("https://www.auctionguy.com/")
    time.sleep(10)
    try:
        driver.find_element(By.CSS_SELECTOR, "a[class='newsletter-close-btn']").click()
    except:
        pass    
    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR,"input[name='keywords']").send_keys(keyword)
    time.sleep(5)
    try:
        driver.find_element(By.CSS_SELECTOR, "a[class='newsletter-close-btn']").click()
    except:
        pass
    time.sleep(5)        
    driver.find_element(By.CSS_SELECTOR,"input[name='submit']").click()
    try:
        driver.find_element(By.CSS_SELECTOR, "a[class='newsletter-close-btn']").click()
    except:
        pass   
    time.sleep(5)
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"span[class='colorblue']").text)
    if totalNoOfItemsOnSite:
        loop=1
    else:
        loop=0    
    actions = ActionChains(driver)
    count=0
    time.sleep(5)
    try:
        driver.find_element(By.CSS_SELECTOR, "a[class='newsletter-close-btn']").click()
    except:
        pass 
    time.sleep(5)        
    data=[]
    for lo in range(loop):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class^='listing-box']"):
            count+=1
            if count%5==0:
                actions.move_to_element(prod).perform()
                time.sleep(2)
            else:
               pass
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='listing-image']").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="" 
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='listing-title']").text)+"\""
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='listing-title']").find_element(By.TAG_NAME,'a').get_attribute('href')
            Lot_No=URL.split('.html')[0][-7:]
            AuctionDate=prod.find_element(By.CSS_SELECTOR,"div[class='listing-date-cat']").text.split("|")[0].strip()
            Auction_Type='For Auction'
            Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='listing-company-loc']").text.split('|')[0].strip()
            Location=prod.find_element(By.CSS_SELECTOR,"div[class='listing-company-loc']").text.split('|')[1].strip()
            Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='listing-title']").text)+"\""
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,imageName])
        if totalNoOfItemsOnSite==0 or len(data)==0:
            driver.close()
            pass
        else:
            datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','imageName'])
            lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','imageName'])        
            datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
            if len(datadf)==0:
                driver.close()
            else:    
                FinalInsertedCount=datadf
                FinalInsertedCountDF=datadf      
                datadf.to_csv(os.path.join(processeddataFloderpath,'auctionGuy_'+keyword+'.csv'),index=False)
                driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]
    