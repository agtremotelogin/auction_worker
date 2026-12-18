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
def theequipmenthub(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No = driver.find_element(By.XPATH,"//p[contains(text(), 'Stock #:')]").text.strip()
            #print("Lot_No1",Lot_No)
        except:				
            try:
                Lot_No = driver.find_element(By.CSS_SELECTOR,"div[class='fl-module fl-module-rich-text fl-node-605c8efc13b56']").find_element(By.TAG_NAME,'p').text.strip()
                #print("Lot_No1",Lot_No)
            except:				
                Lot_No =driver.find_element(By.XPATH,"//[@id='fl-main-content']/div[2]/div[2]/div/div[2]/div[1]/div[2]/div/div[3]/div/div/p").text 
        print(Lot_No)        
        try:
            driver.find_element(By.CSS_SELECTOR,"div[class='fl-button-wrap fl-button-width-auto fl-button-left fl-button-has-icon']").find_element(By.TAG_NAME,'a').click()
            time.sleep(1)
        except:				
            pass 
        try:
            Location=driver.find_element(By.XPATH,"//span[contains(text(), 'Location: ')]").find_element(By.XPATH,'..').text.strip()
        except:
            try:
                Location=driver.find_element(By.CSS_SELECTOR,"div[class='tables']").find_elements(By.TAG_NAME,'li')[2].text.strip()
            except:
                Location='N/A'
        print(Location) 					
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"span[class='woocommerce-Price-amount amount']").text
        except:
            AuctionDate ="For Sale"                
        return pd.Series([Lot_No,Location,AuctionDate])    
    
    driver.get("https://theequipmenthub.com/?s=&post_type=product")
    time.sleep(5)    
    loops=""   	
    if driver.find_elements(By.XPATH,"//h3[contains(text(), 'Unfortunately, we do not have anything that fits those terms. Please try another search.')]"):
        loops=False	
    else:
        data=[]
        loop=True
        while loop:
            noofprod1 = len(driver.find_elements(By.CSS_SELECTOR,"div[class='fl-post-column']"))
            print(noofprod1)
            for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='fl-post-column']"):
                try:
                    Img_URL = prod.find_element(By.CSS_SELECTOR,"div[class='fl-post-image']").get_attribute('style').split("('")[1].split("')")[0]
                    print("img1",Img_URL)
                except:					
                    Img_URL = "N/A"
                Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h2[class='fl-post-title']").text.strip())+"\""
                print(Item_Name)
                try:
                    Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h2[class='fl-post-title']").text.strip())+"\""
                except:				
                    Description = ""      
                print(Description)                
                Auctioneer = "theequipmenthub"
                Auction_Type ="For Sale"
                URL = uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='all-link']").get_attribute('href'))
                print("URL1",URL)
                if URL !='Available':				
                    data.append([Item_Name, Auction_Type, Auctioneer, URL, Img_URL,Description])
                else:
                    pass                
            try:
                driver.find_element(By.CSS_SELECTOR,"a[class='next page-numbers']").click()
                time.sleep(10)
            except:
                loop=False            
			
    if loops==False:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auction_Type','Auctioneer','URL','Img_URL','Description'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auction_Type','Auctioneer','URL','Img_URL','Description'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Lot_No','Location','AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]    
    

    
    
    