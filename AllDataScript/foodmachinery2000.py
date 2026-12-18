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
def foodmachinery2000(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No=driver.find_element(By.CSS_SELECTOR, "span[class='sku']").text
            print(Lot_No)
        except: 
            Lot_No="N/A" 
        print(Lot_No)
        Location="USA"        
        try:
            Description = driver.find_element(By.CSS_SELECTOR, "div[class='woocommerce-product-details__short-description']").text
            print(Description)
        except:					
            Description = "N/A"	
        AuctionDate = ""            
        return pd.Series([Lot_No,Location,Description, AuctionDate])  
  
    driver.get("https://www.foodmachinery2000.com/?post_type=product&s=")
    time.sleep(10)
    try:
        loops=int(driver.find_element(By.XPATH,"//nav[@class='woocommerce-pagination']/a[@class='page-numbers'][last()]").text)
    except:
        loops=0
    data=[]       
    for lo in range(loops):                
        for prod in driver.find_elements(By.CSS_SELECTOR, "li[class^='product type-product']"):
            Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h2[class='woocommerce-loop-product__title']").text)+"\""
            print(Item_Name)                
            Auctioneer = "foodmachinery2000"
            Auction_Type ="For Sale"
            URL = uniqueLotNo(prod.find_element(By.TAG_NAME, "a").get_attribute('href'))
            print(URL)           		
            
            try:    
                Img_URL = prod.find_element(By.TAG_NAME, "img").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL = "N/A"		
            if URL !='Available':     
                data.append([Item_Name, Auction_Type, Auctioneer, Img_URL, URL])
            else:
                pass            
        try:
            driver.find_element(By.XPATH, "//nav[@class='woocommerce-pagination']/a[last()]").click()
            time.sleep(5)
        except:
            pass                
				
    if loops==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Item_Name','Auction_Type', 'Auctioneer', 'Img_URL', 'URL'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Item_Name','Auction_Type', 'Auctioneer', 'Img_URL', 'URL'])        
        if len(datadf)==0:
            driver.close()
        else:   
            datadf[['Lot_No','Location','Description','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 


    