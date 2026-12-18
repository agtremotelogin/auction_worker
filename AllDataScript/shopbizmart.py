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
def shopbizmart(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)        
        try:
            Location=driver.find_element(By.XPATH,"//strong[contains(text(), 'Location:')]").find_element(By.XPATH,'..').text.strip()
        except:
            Location='N/A'
        print(Location) 					
        try:
            AuctionDate=driver.find_element(By.XPATH,"//strong[contains(text(), 'Price: ')]").find_element(By.XPATH,'..').text
        except:
            AuctionDate ="For Sale"                
        return pd.Series([Location,AuctionDate])   
    
    driver.get("https://www.shopbizmart.com/search?keyword=&Submit=GO")
    time.sleep(10)      
    try:	
        driver.find_element(By.CSS_SELECTOR,"div[class='frame-container']").driver.find_element(By.CSS_SELECTOR,"div[type='button']").click()
        time.sleep(3)
    except:	
        pass	
    loops=""   	
    if driver.find_elements(By.XPATH,"//h1[contains(text(), 'No Results')]"):
        loops=False	
    else:
        data=[]
        loop=True
        while loop:
            noofprod1 = len(driver.find_elements(By.CSS_SELECTOR,"div[class='prod prod1']"))
            print(noofprod1)
            for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='prod prod1']"):
                try:
                    Img_URL = prod.find_element(By.CSS_SELECTOR,"a[class='product_link']").find_element(By,TAG_NAME,'img').get_attribute('src')
                    print("img1",Img_URL)
                except:					
                    Img_URL = "N/A"
                Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='par1 text-center link-bold']").text.strip())+"\""
                print(Item_Name)
                try:
                    Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='par1 text-center link-bold']").text.strip())+"\""
                except:				
                    Description = ""      
                print(Description)                
                Auctioneer = "shopbizmart"
                Auction_Type ="For Sale"
                URL = uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='product_link']").get_attribute('href'))
                print("URL1",URL)
                Lot_No=URL[-4:]
                if URL !='Available':				
                    data.append([Lot_No,Item_Name, Auction_Type, Auctioneer, URL, Img_URL,Description])
                else:
                    pass                
            try:
                driver.find_element(By.CSS_SELECTOR,"a[class='next page-numbers']").click()
                time.sleep(10)
            except:
                pass				
                loop=False            
			
    if loops==False:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Auctioneer','URL','Img_URL','Description'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Auctioneer','URL','Img_URL','Description'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Location','AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    

    
    
    