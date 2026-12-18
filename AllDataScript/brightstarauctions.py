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
def brightstarauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()                
    driver.get("https://brightstarauctions.com/auctionitem/")
    time.sleep(10)
    try:
       driver.find_element(By.CSS_SELECTOR,"img[class='cp-target cp-field-element cp-close-image cp-img-lazy']").click()
    except:
        pass
    alldata = int(driver.find_element(By.CSS_SELECTOR,"span[class='wpgb-result-count']").text.split()[0])
    print(alldata)    
    SCROLL_PAUSE_TIME = 20    
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:    
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight - 1300);")
        time.sleep(SCROLL_PAUSE_TIME)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            coma=len(driver.find_elements(By.XPATH,"//div[@class='oxy-dynamic-list wpgb-enabled']/div[@class='ct-div-block']"))
            print(coma)            
            if alldata== coma:
                break
        last_height = new_height       
    data=[]       
    try:
        driver.find_element(By.CSS_SELECTOR,"div[class='ct-code-block oxy-close-modal']").click()
    except:
        pass
    #actions = ActionChains(driver)    
    for prod in driver.find_elements(By.XPATH, "//div[@class='oxy-dynamic-list wpgb-enabled']/div[@class='ct-div-block']"):
        #actions.move_to_element(prod).perform()    
        Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "div[class='ct-code-block auction-item-feed-title single-ellipsis']").text)+"\""
        Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "div[class='ct-code-block auction-item-feed-description line-clamp']").text)+"\""
        print(Item_Name)
        print(Description)
        try:
            Img_URL=prod.find_element(By.CSS_SELECTOR, "div[class='ct-div-block auction-item-feed-img']").get_attribute('style').split('("')[1].split('"')[0]
            print(Img_URL)
        except:
            Img_URL="N/A"    
        Location="N/A" 	
        try:
            AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[class='ct-span']").text
            print(AuctionDate)
        except:
            AuctionDate="N/A"		
        Auctioneer='brightstarauctions'        
        				
        URL=uniqueLotNo(prod.find_element(By.XPATH,"//a[contains(text(),'Bid On Item')]").get_attribute('href'))
        print(URL)
        Auction_Type = 'For Auction'
        Lot_No=URL[-8:]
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
    

   