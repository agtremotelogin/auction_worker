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
def rockanddirt(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Auctioneer = driver.find_element(By.CSS_SELECTOR, "h3[class='jsx-265851473']").text
            print(Auctioneer)  
        except:
            Auctioneer = "rockanddirt"        
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR, "div[class='jsx-1787777273 desc__inner']").text)+"\""
            print(Description)
        except:
            try:		
                Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR, "div[class='jsx-1787777273 desc__inner']").find_element(By.TAG_NAME,"p").text)+"\""
                print(Description)
            except:	
                Description='N/A'
        AuctionDate='N/A'        
        try:
            Location=driver.find_element(By.CSS_SELECTOR, "span[class='jsx-2422727694 jsx-1371096899 no-location']").text.strip()
            print(Location)
        except:
            Location='N/A'		
        	                       
        return pd.Series([Location,AuctionDate, Auctioneer, Description])	
    driver.get("https://www.rockanddirt.com/auctions/all-listings-for-sale")
    time.sleep(10)    
    totalnoofitemsonsite=int(driver.find_element(By.CSS_SELECTOR, "p[class='results-count st-results-count']").text.split()[0].replace(",",""))
    if totalnoofitemsonsite==0:
        loops=0            
    else:        
        loops=int(totalnoofitemsonsite/20)+1              
    data=[]    
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='jsx-91414377 jsx-3324812262 srp-c__content']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h6").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR, "img").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[class='srp-c__photo-wrap']").get_attribute('href'))
            print(URL)
            Lot_No=URL[-8:]            
            Auction_Type ='For Auction'
            if URL !='Available':
                data.append([Lot_No,Item_Name,Auction_Type,Img_URL,URL])
            else:
                pass            
        try:
            driver.find_element(By.XPATH, "//ul[@class='ais-Pagination-list']/li[last()-1]/a").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Img_URL','URL'])        
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate','Auctioneer','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]          