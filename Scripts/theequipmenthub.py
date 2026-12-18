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
def theequipmenthub(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)        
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
        return pd.Series([Location,AuctionDate])    
    
    driver.get("https://theequipmenthub.com/?s=")
    time.sleep(5) 
    driver.find_element(By.ID,"woocommerce-product-search-field-1").send_keys(keyword)
    time.sleep(2)  			
    time.sleep(2)
    try:    
        driver.find_elements(By.XPATH,"//button[@class='wp-element-button']")[2].click()
        time.sleep(5)
    except:
        driver.find_element(By.XPATH,"//*[@id='fl-main-content']/div[1]/div[2]/div/div[2]/div/div/div/div/div/div/div/form/button").click()
        time.sleep(5)
    
    loops=""
    data=[]   	
    loops=True
    while loops:
        if driver.find_elements(By.CSS_SELECTOR,"div[class='fl-post-column']"):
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
                URL = prod.find_element(By.CSS_SELECTOR,"a[class='all-link']").get_attribute('href')
                print("URL1",URL)
                Lot_No=URL[-10:]
                try:
                    imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
                except:
                    imageName='Not available'				
                data.append([Item_Name, Auction_Type, Auctioneer, URL, Img_URL,Description,Lot_No,imageName])
            try:
                driver.find_element(By.CSS_SELECTOR,"a[class='next page-numbers']").click()
                time.sleep(10)
            except:
                loops=False
        else:
            loops=False        
			
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auction_Type','Auctioneer','URL','Img_URL','Description','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auction_Type','Auctioneer','URL','Img_URL','Description','Lot_No','imageName'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'theequipmenthub_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Location','AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf 			
            datadf.to_csv(os.path.join(processeddataFloderpath,'theequipmenthub_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]    
    

    
    
    