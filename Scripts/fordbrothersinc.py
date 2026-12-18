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
from filterScripts import filterdataframe,removeSpecialChars
def fordbrothersinc(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No=driver.find_element(By.XPATH, "//*[@class='tle aucdttle']/h3").text.split()[1]
            print(Lot_No)
        except:
            try:		
                Lot_No=driver.find_element(By.CSS_SELECTOR, "span[class='sale-no']").text
                print(Lot_No)
            except:	
                Lot_No=	'N/A'		
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR, "div[class='content ins_cnt description-info-content']").text.split('\n')[0])+"\""
            print(Description)
        except:
            try:		
                Description="\""+removeSpecialChars(driver.find_element(By.XPATH, "//*[@id='lot-details-desc-info']/section/div/p").text)+"\""
                #print(Description)
            except:	
                Description='N/A'
        try:
            AuctionDate=driver.find_element(By.XPATH, "//h3/span[@id='auc-starts-ending-date']").text.strip()
            print(AuctionDate)
        except:
            AuctionDate='N/A'        
        driver.find_element(By.CSS_SELECTOR, "a[class='aucinfo']").click()
        time.sleep(2)
        try:
            Location=driver.find_element(By.CSS_SELECTOR, "p[class='mb-0 handCursor']").text.strip()
            print(Location)
        except:
            Location='N/A'			
        	                       
        return pd.Series([Lot_No,Location,AuctionDate,Description])	
    driver.get("https://www.fordbrothersinc.com/search/auctions/all-sales/ending-soon/all-categories/all-locations?terms=")

    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR, "input[id='navbar-desktop-search-input']").send_keys(keyword,Keys.ENTER)
    time.sleep(10)	
    totalnoofitemsonsite=int(driver.find_element(By.CSS_SELECTOR, "p[class='small mb-1']").text.split()[0])
    print(totalnoofitemsonsite)
    if totalnoofitemsonsite==0:
        loops=0            
    else:
        loops=int(totalnoofitemsonsite/48)+1
    #print(loops)            
    data=[]
    print(len(driver.find_elements(By.CSS_SELECTOR, "div[class='card lot-tile  ']")))
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='card lot-tile  ']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.XPATH, "//div[@class='card-body']//h3").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.XPATH, "//div[@class='card-img-top']//img").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.XPATH, "//div[@class='card-img-top']/a").get_attribute('href')
            print(URL)
            Auctioneer='kaufmanauctionswv'
            Auction_Type ='For Auction'
            data.append([Item_Name,Auctioneer,Auction_Type,Img_URL,URL])
        try:
            actions = ActionChains(driver)
            actions.move_to_element(driver.find_element(By.LINK_TEXT, str(lo+2))).perform()
            driver.find_element(By.LINK_TEXT, str(lo+2)).click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','Img_URL','URL'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'fordbrothersinc_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Lot_No','Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf              
            datadf.to_csv(os.path.join(processeddataFloderpath,'fordbrothersinc_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount)]            