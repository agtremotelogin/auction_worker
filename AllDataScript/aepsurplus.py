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
def aepsurplus(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
   
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No=driver.find_element(By.XPATH,"//div[@class='details_table main_details_table']/div[1]/span[2]").text
        except:            
            Lot_No=""
        print(Lot_No)
        
        try:
            Description = "\""+removeSpecialChars(driver.find_element(By.XPATH, "//section[@class='page_padding divided_section'][1]").text)+"\""
            print(Description)
        except:					
            Description = "N/A"	      		
       
        return pd.Series([Lot_No, Description])  
  
    driver.get("https://www.aepsurplus.com/custom/auctionIndex.cfm")
    time.sleep(10)   
    while True:
        try:
            loadMoreButton = driver.find_element(By.CSS_SELECTOR,"button[class='outline_button transparent black_theme']")
            time.sleep(2)
            loadMoreButton.click()
            time.sleep(5)                   
        except:
            break  
            
    data=[]
    for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='item_grid_element_wrapper']"):                               
        Auctioneer = "aepsurplus"
        Auction_Type ="For Auction"
        try:
            Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "p[class='item_label']").text)+"\""
            print(Item_Name)
        except:
            Item_Name=""
        URL = uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[class='item_grid_element']").get_attribute('href'))
        print(URL)       
        try:    
            Img_URL = prod.find_element(By.CSS_SELECTOR, "img[class='item_thumbnail lazyloaded']").get_attribute('src')
            print(Img_URL)
        except:
            Img_URL = "N/A"		
        try:
            Location=prod.find_element(By.XPATH, "//p[contains(text(),'Location: ')]").text.split('Location:')[1].strip()
            print(Location)
        except: 
            Location="N/A"
        try:
            AuctionDate=prod.find_element(By.XPATH, "//p[contains(text(),'End Time: ')]").text.split('End Time:')[1].strip()
            print(AuctionDate)
        except: 
            AuctionDate="N/A"
        if URL !='Available':            
            data.append([Auction_Type, Auctioneer, Img_URL, URL,Item_Name,Location,AuctionDate])
        else:
            pass 			
    
    datadf = pd.DataFrame(data, columns=['Auction_Type', 'Auctioneer', 'Img_URL', 'URL','Item_Name','Location','AuctionDate'])
    lengthOfDataFrame=pd.DataFrame(data, columns=['Auction_Type', 'Auctioneer', 'Img_URL', 'URL','Item_Name','Location','AuctionDate'])        
    if len(datadf)==0:
        driver.close()
    else:   
        datadf[['Lot_No','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)        
        datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
        FinalInsertedCount=datadf             
        FinalInsertedCountDF =datadf           
        driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 


    