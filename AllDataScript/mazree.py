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
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def mazree(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()        
    driver.get("https://www.mazree.com/smart-auctions")
    time.sleep(10)
    SCROLL_PAUSE_TIME = 5
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:    
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_PAUSE_TIME)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height
        
    data=[]    
    for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='card auction-item']"):        
        Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h4[class='card-title']").text)+"\""
        Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h4[class='card-title']").text)+"\""
        print(Item_Name)
        try:
            Img_URL=prod.find_element(By.CSS_SELECTOR, "img[class='card-img-top']").get_attribute('src')
            print(Img_URL)
        except:
            Img_URL="N/A"    
        try:
            Location=prod.find_element(By.XPATH,"//div[@class='card-block smaller']/div[1]/text()[2]").text.strip()
            print(Location)
        except:
            try:
                Location=prod.find_element(By.XPATH,"//label[contains(text(),'Pickup Location:')]").find_element(By.XPATH,"..").text.split('Pickup Location:')[1].strip()
                print(Location)
            except:
                Location="US" 	
        try:
            AuctionDate=prod.find_element(By.CSS_SELECTOR,"div[class='time-remaining']").find_element(By.TAG_NAME,'span').text.strip()
            print(AuctionDate)
        except:
            AuctionDate="00/00/0000"		
        Auctioneer='mazree'
        URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"h4[class='card-title']").find_element(By.TAG_NAME, 'a').get_attribute('href'))
        print(URL)        
        Lot_No=URL.split('smart-auctions/')[1].split('/')[0]
        print(Lot_No)        
        Auction_Type = 'For Auction'
        if URL !='Available':        
            data.append([Lot_No,Item_Name,Description,Auctioneer,Location,Auction_Type,Img_URL,AuctionDate,URL])
        else:
            pass        
    
    datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL'])
    lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL'])    
    if len(datadf)==0:
        driver.close()
    else:
        datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
        FinalInsertedCount=datadf             
        FinalInsertedCountDF =datadf           
        driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    

   