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
def greenandsons(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()        
    driver.get("https://www.greenandsons.com/inventory/?%2Flistings%2Fsearch%3F=1&accountcrmid=66760&settingscrmid=66760&ftr=1&keywords=&submit=Submit")
    time.sleep(10)           
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"h1[class='list-title']").find_element(By.CSS_SELECTOR, "span[class='list-listings-count']").text.split('of')[1].split()[0].strip())
    print(totalNoOfItemsOnSite)
    loops = ""
    if totalNoOfItemsOnSite==0:
        loops=0	
    else:         
        loop=True    
        data=[]
        while loop:               
            actions = ActionChains(driver)
            time.sleep(2)	
            for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='list-listing-wrapper']"):
                actions.move_to_element(prod).perform()
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h3[class='listing-portion-title']").text)+"\""
                Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h3[class='listing-portion-title']").text)+"\""
                print(Item_Name)
                try:
                    Img_URL=prod.find_element(By.CSS_SELECTOR, "div[class='listing-image-blur']").find_element(By.TAG_NAME, 'img').get_attribute('src')
                    print(Img_URL)
                except:
                    Img_URL="N/A"    
                try:
                    Location=prod.find_element(By.CSS_SELECTOR,"div[class='machine-location']").text
                    print(Location)
                except:
                    Location="N/A" 	
                try:
                    AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[class='add-update-time']").text
                    print(AuctionDate)
                except:
                    AuctionDate="N/A"		
                try:
                    Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='listing-dealer-info']").find_element(By.CSS_SELECTOR,"span[class='spec-value']").text
                    print(Auctioneer)
                except:
                    Auctioneer='greenandsons'	
                try:
                    Lot_No=prod.find_element(By.CSS_SELECTOR,"a[class='list-listing-title-link']").get_attribute('href').split('for-sale/')[1].split('/')[0]
                    print(Lot_No)
                except:
                    try:
                        Lot_No=prod.find_element(By.CSS_SELECTOR,"a[class='list-listing-title-link']").get_attribute('href').split('online/')[1].split('?')[0]
                        print(Lot_No)
                    except:			
                        Lot_No='N/A'					
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='list-listing-title-link']").get_attribute('href'))
                print(URL)
                Auction_Type = 'For Sale'
                if URL !='Available':
                    data.append([Lot_No,Item_Name,Description,Auctioneer,Location,Auction_Type,Img_URL,AuctionDate,URL])
                else:
                    pass                
            try:                    
                driver.find_element(By.CSS_SELECTOR, "button[aria-label='Next Page']").click()
                time.sleep(10)
            except:
                loop = False
                pass
            
    if loops==0:
        driver.close()
    else:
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
        
    

   