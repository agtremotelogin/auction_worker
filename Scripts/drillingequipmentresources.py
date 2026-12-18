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
def drillingequipmentresources(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get("https://drillingequipmentresources.com/")
    time.sleep(20) 
    driver.find_element(By.CSS_SELECTOR,"input[id='dgwt-wcas-search-input-1']").send_keys(keyword,Keys.ENTER) 
    time.sleep(1) 
    # driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-default btn-sm']").click()
    time.sleep(5)     
    if driver.find_element(By.XPATH,"//p[contains(text(), 'No products were found matching your selection.')]"):
        loopNoOfTime=0	
    else:  
        totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"p[class='woocommerce-result-count']").text.split('of')[1].split(' ')[0].strip())
        loopNoOfTime=int(totalNoOfItemsOnSite/100)+1
        
    data=[]
    for lo in range(loopNoOfTime):
        for prod in driver.find_element(By.CSS_SELECTOR,"ul[class='products columns-5']").find_elements_by_tag_name('li'):              
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h2[class='woocommerce-loop-product__title']").text)+"\""
            try:
                Lot_No=prod.find_element(By.CSS_SELECTOR,"a[class='button product_type_simple add_to_cart_button ajax_add_to_cart ']").get_attribute('data-product_id')
            except:
                Lot_No="" 		
            Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h2[class='woocommerce-loop-product__title']").text)+"\""
            #print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='attachment-woocommerce_thumbnail size-woocommerce_thumbnail']").get_attribute('src')
                #print(Img_URL)
            except:
                Img_URL="N/A"  
            Location="5153 S 94th E Ave,Tulsa, OK 74145"   
            AuctionDate="For Sale" 			
            URL=prod.find_element(By.CSS_SELECTOR,"a[class='ast-loop-product__link']").get_attribute('href')
            #print(URL)
            Auctioneer='drillingequipmentresources'
            Auction_Type = 'For Sale'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"a[class='next page-numbers']").click()
            time.sleep(20)
        except:
            pass
            
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'drillingequipmentresources_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'drillingequipmentresources_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]   
    

    
    
    