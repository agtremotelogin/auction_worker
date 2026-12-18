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
def degreemachinery(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(3)              
        Lot_No=	''		
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR, "div[class='product-short-description']").text)+"\""
            print(Description)
        except:
            Description='N/A'
        AuctionDate=''       
        Location=''        	                       
        return pd.Series([Lot_No,Location,AuctionDate, Description])	
    driver.get("https://360degreemachinery.com/page/5/?s&post_type=product")
    time.sleep(10)    
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:    
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight - 1300);")    
        time.sleep(10)    
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height
    data=[]    
    for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='col-inner']"):            
        Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "p[class='name product-title woocommerce-loop-product__title']").text)+"\""
        print(Item_Name)
        try:
            Img_URL=prod.find_element(By.CSS_SELECTOR, "div[class='image-zoom']").find_element(By.TAG_NAME,"img").get_attribute('src')
            print(Img_URL)
        except:
            Img_URL="N/A"                
        URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "p[class='name product-title woocommerce-loop-product__title']").find_element(By.TAG_NAME,"a").get_attribute('href'))
        print(URL)            
        Auction_Type ='For Sale'
        try:
            Auctioneer = prod.find_element(By.CSS_SELECTOR, "div[class='title-wrapper']").text
            print(Auctioneer)  
        except:
            Auctioneer = "degreemachinery"
        if URL !='Available':               
            data.append([Auctioneer,Item_Name,Auction_Type,Img_URL,URL])
        else:
            pass   
    
    datadf=pd.DataFrame(data,columns=['Auctioneer','Item_Name','Auction_Type','Img_URL','URL'])
    lengthOfDataFrame=pd.DataFrame(data,columns=['Auctioneer','Item_Name','Auction_Type','Img_URL','URL'])    
    if len(datadf)==0:
        driver.close()
    else:		
        datadf[['Lot_No','Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
        datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
        FinalInsertedCount=datadf             
        FinalInsertedCountDF =datadf           
        driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]          