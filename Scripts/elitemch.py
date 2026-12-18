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
def elitemch(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No=URL[-9:-1]
            print(Lot_No)
        except:
            Lot_No=	'N/A'	
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR, "div[class='post-content']").find_elements(By.TAG_NAME,'p')[1].text)+"\""
            print(Description)
        except:
            try:		
                Description="\""+removeSpecialChars(driver.find_element(By.XPATH, "//div[@class='post-content']/p[1]").text)+"\""
                print(Description)
            except:	
                Description='N/A'
        try:
            Img_URL=driver.find_element(By.CSS_SELECTOR, "div[class='pic']").find_element(By.TAG_NAME,'img').get_attribute('src')
            print(Img_URL)
        except:
            try:		
                Img_URL=driver.find_element(By.XPATH, "//div[@class='pic']//img").get_attribute('src')
                print(Img_URL)
            except:	
                Img_URL='N/A' 
        
        try:
            Location=driver.find_element(By.CSS_SELECTOR, "p[class='mb-0 handCursor']").text.strip()
            print(Location)
        except:
            Location='N/A'
        try:
            imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
        except:
            imageName='Not available'    
        
        return pd.Series([Lot_No,Location,Img_URL,Description,imageName])	
    driver.get("https://elitemch.com/auction/")
    time.sleep(10)    
    driver.find_elements(By.CSS_SELECTOR, "input[class='search-field']")[1].send_keys(keyword,Keys.ENTER)
    time.sleep(10)	
    
    loop1 = driver.find_element(By.CSS_SELECTOR, "div[class='page-title']").find_element(By.TAG_NAME, 'p').text.split()[1]   
    loop2 = loop1[2:]
    loops = int(loop2)            
    data=[]
    
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='post-header']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h2[class='post-title']").text)+"\""
            print(Item_Name)
                         
            URL=prod.find_element(By.CSS_SELECTOR, "h2[class='post-title']").find_element(By.TAG_NAME,'a').get_attribute('href')
            print(URL)
            try:
                AuctionDate=prod.find_element(By.CSS_SELECTOR, "p[class='post-meta']").text.strip()
                print(AuctionDate)
            except:
                AuctionDate='N/A'       
            Auctioneer=prod.find_element(By.CSS_SELECTOR, "p[class='post-categories']").text
            print(Auctioneer)
            Auction_Type ='For Auction'
            data.append([Item_Name,Auctioneer,Auction_Type, AuctionDate, URL])
        try:
            driver.find_element(By.CSS_SELECTOR,"li[class='archive-nav-older']").find_element(By.TAG_NAME,'a').click()
            
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','AuctionDate','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','AuctionDate','URL'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'elitemch_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Lot_No','Location','Img_URL','Description','imageName']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'elitemch_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]           