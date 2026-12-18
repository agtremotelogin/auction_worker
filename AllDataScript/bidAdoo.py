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
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def bidAdoo(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    driver.get("https://www.bidadoo.com/auctions")
    time.sleep(12) 
    try:
        #driver.find_element_by_css_selector("button[class='btn btn-default newsletter-btn']").click()
        driver.find_element(By.CSS_SELECTOR,"button[id='onesignal-slidedown-cancel-button']").click()
    except:
        pass
          
    try:
        driver.switch_to.frame("lightbox-iframe-c7096f92-4ac2-4e69-839f-f2306ee22cb8") 
        time.sleep(3)
        driver.find_element(By.CSS_SELECTOR,"button[id='button3']").click()
        time.sleep(3)
        driver.switch_to.default_content()
    except:
        pass   
    time.sleep(2)
     
    try:
        driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-collapse recs-collapse']").click()
    except:
        pass
    if driver.find_elements(By.CSS_SELECTOR,"div[style='text-align:center;margin-top:40px']"):
        totalNoOfItemsOnSite=0
    else:
        totalNoOfItemsOnSite=len(driver.find_elements(By.CSS_SELECTOR,"div[class='col-sm-6 col-md-3 category__ct']"))  
        print(totalNoOfItemsOnSite)
    data=[]
    if totalNoOfItemsOnSite==0:
        driver.close()
    else:    
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='col-sm-6 col-md-3 category__ct']"):
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='category__img']").get_attribute('src')
            except:
                Img_URL=""
            try:
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='category__butt bid']").get_attribute('href'))
            except:
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class=' category__it']").find_element(By.TAG_NAME,"a").get_attribute('href'))
            Lot_No=URL.split('itm/')[1].split('?')[0]
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='category__head']").text)+"\""
            Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='category__head']").text)+"\""
            Location=prod.find_element(By.CSS_SELECTOR,"div[class='category__txt text-center']").find_elements(By.TAG_NAME,"p")[1].text
            AuctionDate=prod.find_element(By.CSS_SELECTOR,"div[class='category__txt text-center']").find_elements(By.TAG_NAME,"p")[2].text.split()[1].strip()
            Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='category__city']").text.split('-')[-1].strip()
            Auction_Type="For Auction"
            if URL !='Available':  
                data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
            else:
                pass             
        
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])        
        if len(datadf)==0:
            driver.close()
        else:       
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]  
