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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def nebraskaprepequipment(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
       
        try:
            Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "div[id='tab1']").text.strip())+"\""
        except:				
            Description = ""      
        print(Description)		
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR, "span[class='theme-money large-title']").text
        except:
            AuctionDate ="For Sale"                
        return pd.Series([Description,AuctionDate])    
    
    driver.get("https://nebraskaprepequipment.com/search")
    time.sleep(5)
    time.sleep(5)	
    driver.find_element(By.CSS_SELECTOR,"input[id='Search']").send_keys(keyword)
    time.sleep(2)     
    driver.find_element(By.CSS_SELECTOR,"button[class='btn search-page-button']").click()
    
    data=[]    
    try:            
        loopNoOfTime=int(driver.find_element(By.XPATH, "//div[@class='pagination large-row']/span[last()-1]/a").text.strip()) 
        print(loopNoOfTime)    
    except:
        loopNoOfTime=0
    for lo in range(loopNoOfTime):    
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='product-block one-quarter small-down--one-half grid-flex__item js-contains-quickbuy']"):
            try:
                Img_URL = prod.find_element(By.CSS_SELECTOR,"img[class='rimage__image fade-in lazyautosizes lazyloaded']").get_attribute('srcset').split(',')[0]                
                print("img1",Img_URL)
            except:
                try:
                    Img_URL = prod.find_element(By.XPATH,"//div[@class='rimage-wrapper ']").find_element(By.TAG_NAME,"img").get_attribute('srcset').split(',')[0]                
                    print("img1",Img_URL)
                except:
                    Img_URL=''            
            Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "a[class='product-block__title-link']").text.strip())+"\""
            print(Item_Name)
            Auctioneer = "nebraskaprepequipment"
            Auction_Type ="For Sale"
            URL = prod.find_element(By.CSS_SELECTOR, "a[class='product-block__title-link']").get_attribute('href')
            print("URL1",URL)
            Location="nebraska"
            Lot_No=URL.split('sid=')[1][0:9]
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Item_Name, Auction_Type, Auctioneer,Location, URL, Img_URL,Lot_No,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR, "span[class='next']").find_element(By.TAG_NAME, 'a').click()
            time.sleep(10)
        except:
            pass            
			
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auction_Type','Auctioneer','Location','URL','Img_URL','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auction_Type','Auctioneer','Location','URL','Img_URL','Lot_No','imageName'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'nebraskaprepequipment.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'ironplanetaa.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]    
    

    
    
    