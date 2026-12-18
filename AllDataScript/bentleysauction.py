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
def bentleysauction(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            driver.find_element(By.XPATH,"//div[@class='moreDetails']/ul/li[5]/a").click()     
        except:
            driver.find_elements(By.XPATH, "//div[contains(text(), 'Item Location')]").click()     
        
        time.sleep(2)
        try:
            Location=driver.find_element(By.CSS_SELECTOR, "div[class='tab-pane active']").text.strip()
            print(Location)
        except:
            try:
                Location=driver.find_element(By.XPATH, "//div[@class='tab-pane active']/div/div")[0].text.strip()
                print(Location)
            except:
                Location='N/A'			
        	                       
        return pd.Series([Location])	
    driver.get("https://www.bentleysauction.com/all-auction-lots")
    time.sleep(20)  
    time.sleep(10)
    time.sleep(10)    
    try:
        loops=int(driver.find_elements(By.XPATH, "//div[@class='pagination']/div[2]/span[@class='total']")[0].text)                   
    except:
        loops = 0
    print(loops)            
    data=[]    
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='lot']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "span[class='title']").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR, "img[class='lot-img']").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[class='imgContainer']").get_attribute('href'))
            print(URL)            
            try:
                AuctionDate = prod.find_element(By.CSS_SELECTOR,"div[class='end-time']").find_element(By.TAG_NAME, "time").text.split()[0]
                print(AuctionDate)
            except:
                AuctionDate="N/A" 
            Lot_No=URL.split('lot/')[1][:6]   
            Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "span[class='title']").text)+"\"" 
            Auctioneer='bentleysauction'
            Auction_Type ='For Auction'
            if URL !='Available':  
                data.append([Item_Name,Auctioneer,Auction_Type,AuctionDate,Lot_No,Description,Img_URL,URL])
            else:
                pass
        try:           
            driver.find_elements(By.CSS_SELECTOR, "a[class='next']")[0].click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','AuctionDate','Lot_No','Description','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auctioneer','Auction_Type','AuctionDate','Lot_No','Description','Img_URL','URL'])        
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
        