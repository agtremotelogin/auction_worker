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
def raargroupusa(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        print("URL", URL)
        time.sleep(2)
        try:
            Location=driver.find_elements(By.CSS_SELECTOR, "span[class='fs14 white']")[1].text
        except:
            Location='N/A'
        print(Location)
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR, "p[class='price ttu mt6']").text
        except:
            AuctionDate ="For Sale"                
        return pd.Series([Location,AuctionDate])    
    
    driver.get("https://www.raargroupusa.com/products")
    time.sleep(5)
    SCROLL_PAUSE_TIME = 2
    # Get scroll height
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:
        # Scroll down to bottom
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        # Wait to load page
        time.sleep(SCROLL_PAUSE_TIME)
        # Calculate new scroll height and compare with last scroll height
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height
     
    loops=''   	
    if driver.find_elements(By.XPATH, "//p[contains(text(), 'No record(s) Found !')]"):
        loops=0
    else:        
        loops=1
    data=[]    
    for loop in range(loops): 
        #actions = ActionChains(driver)
        #print(int(driver.find_elements(By.CSS_SELECTOR, "li[class='xitemContainer']")))            
        for prod in driver.find_elements(By.CSS_SELECTOR, "li[class='xitemContainer']"):
            #actions.move_to_element(prod).perform()
            try:
                Img_URL = prod.find_element(By.CSS_SELECTOR, "img[class='img-responsive']").get_attribute('src')
                print("img1",Img_URL)
            except:					
                Img_URL = "N/A"
            Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "p[class='pro-head-1']").find_element(By.TAG_NAME, 'a').text.strip())+"\""
            print(Item_Name)                			
            try:
                Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "span[class='text-center fs13 weight400']").text.strip())+"\""
            except:				
                Description = ""      
                print(Description)
            Auctioneer = "raargroupusa"
            Auction_Type ="For Sale"
            URL = uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "p[class='pro-head-1']").find_element(By.TAG_NAME, 'a').get_attribute('href'))
            print("URL1",URL)
            try:
                Lot_No = prod.find_element(By.CSS_SELECTOR, "p[class='text-center']").find_element(By.TAG_NAME, 'a').get_attribute('href').split('now/')[1].strip()
                #print("Lot_No1",Lot_No)
            except:				
                Lot_No ="N/A" 
                print(Lot_No)
            if URL !='Available':				
                data.append([Img_URL,Item_Name,Description, URL,Auction_Type,Auctioneer,Lot_No])
            else:
                pass               
			
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','Item_Name','Description', 'URL','Auction_Type','Auctioneer','Lot_No'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','Item_Name','Description', 'URL','Auction_Type','Auctioneer','Lot_No'])         
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Location','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]), axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    

    
     

    