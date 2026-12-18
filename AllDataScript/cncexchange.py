import os
import time
from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import pandas as pd
import re
from selenium.webdriver.common.action_chains import ActionChains
import numpy as np
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from datetime import datetime
from datetime import date
import glob
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
options = Options()
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from path import Path
import logging
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def cncexchange(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No=driver.find_element(By.XPATH,"//div[contains(text(),'Serial Number')]").find_element(By.XPATH,"..").text
        except:
            Lot_No=""
        print(Lot_No)    
        try:
            Location=driver.find_element(By.XPATH, "//div[contains(text(),'Location')]").find_element(By.XPATH,"..").text
            print(Location)
        except: 
            Location="N/A" 
        print(Location)
        try:
            Description = driver.find_element(By.CSS_SELECTOR, "div[class='views-field views-field-field-specifications']").text
            print(Description)
        except:					
            Description = "N/A"	
        		
        AuctionDate = "N/A"
        try:
            Item_Name = "\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR, "div[class='views-field views-field-field-machine-title']").text)+"\""
            print(Item_Name)
        except:
            Item_Name=""        
        return pd.Series([Item_Name,Lot_No,Location,Description, AuctionDate])  
  
    driver.get("https://www.cncexchange.com/search?keywords=")
    time.sleep(10)
   
    data=[]
    totalNoOfItemsOnSite=len(driver.find_elements(By.XPATH, "//div[@class='views-infinite-scroll-content-wrapper clearfix']//div[@class='views-row']"))    
    data=[]
    if totalNoOfItemsOnSite==0:
        totalNoOfItemsOnSite=0	
    else:         
        loop=True        
        while loop:    
            for prod in driver.find_elements(By.XPATH, "//div[@class='views-infinite-scroll-content-wrapper clearfix']//div[@class='views-row']"):                               
                Auctioneer = "cncexchange"
                Auction_Type ="For Sale"
                URL = uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[class='overlay-link']").get_attribute('href'))
                print(URL)       
                try:    
                    Img_URL = prod.find_element(By.CSS_SELECTOR, "span[class='field-content']").find_element(By.TAG_NAME,"img").get_attribute('src')
                    print(Img_URL)
                except:
                    Img_URL = "N/A"		
                if URL !='Available':   
                    data.append([Auction_Type, Auctioneer, Img_URL, URL])
                else:
                    pass                
            try:
                loadMoreButton = driver.find_element(By.CSS_SELECTOR,"a[class='button']")
                time.sleep(2)
                loadMoreButton.click()
                time.sleep(5)                   
            except:
                try:
                    driver.find_element(By.LINK_TEXT,"Load More").click()
                    time.sleep(10)
                except:            
                    loop=False         
				
    if totalNoOfItemsOnSite==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Auction_Type', 'Auctioneer', 'Img_URL', 'URL'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Auction_Type', 'Auctioneer', 'Img_URL', 'URL'])             
        if len(datadf)==0:
            driver.close()
        else:   
            datadf[['Item_Name','Lot_No','Location','Description','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)            
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 


    