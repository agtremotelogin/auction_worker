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
def bidbrown(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):   
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(5)            
        try:
            AuctionDate = driver.find_elements(By.CSS_SELECTOR,"div[class^='ten wide column']")[0].text.strip()
            print(AuctionDate)
        except:
            try:
                AuctionDate = driver.find_element(By.XPATH,"//div[contains(text(), 'Live auction')]").find_element(By.XPATH,'..').text.split(':')[1].strip()
            except:
                try:
                    AuctionDate= driver.find_element(By.XPATH,"//div[contains(text(), 'Timed auction')]").find_element(By.XPATH,'..').text.strip()
                except:
                    AuctionDate='00/00/0000'       
        Location= ""       
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"div[class='ten wide column']").text
        except:
            Location="N/A"
        try:
            Description=driver.find_element(By.CSS_SELECTOR,"div[class='ui tab active']").text
        except:
            Description="N/A"    
        return pd.Series([AuctionDate,Location,Description])	

    driver.get("https://bid.brown-co.com/auctions")
    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR,"input[id='header-search']").send_keys(keyword)
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"button[class='ui primary button mobile hidden']").click()
    time.sleep(10)
    datas=''
    loops=''
    try:    
        datas=int(driver.find_element(By.CSS_SELECTOR,"div[class='ui message']").text.split('found')[1].split()[0].strip())
    except:
        loop=True    
    data = []
    if(datas==0):
        loops=0
    else:   
        while loop:          
            for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='column lot-grid-column']"):           
                try:
                    Img_URL=prod.find_element(By.CSS_SELECTOR,"img[name='lot-image']").get_attribute('src')
                except:	
                    Img_URL="N/A"			
                print(Img_URL)
                Lot_No = prod.find_element(By.CSS_SELECTOR,"div[class='meta lot-number']").text
                print(Lot_No)
                Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"a[name='lot-title']").text)+"\""
                print(Item_Name)		
                URL = prod.find_element(By.CSS_SELECTOR,"a[name='lot-title']").get_attribute('href')          
                Auctioneer = "bidbrown"			
                Auction_Type ='For Auction'
                try:
                    imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
                except:
                    imageName='Not available'
                data.append([Img_URL,Auction_Type,Item_Name,Lot_No, URL, Auctioneer,imageName])
            try:           
                driver.find_element(By.XPATH,"//div[@class='ui mini pagination menu mobile hidden']/a[last()]/i").click()			
                time.sleep(10)	
            except:
                try:
                    driver.find_element(By.XPATH,"//div[@class='ui mini pagination menu mobile hidden']/a[last()]").click()			
                    time.sleep(10)
                except:                         
                    loop=False            
    if loops == 0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Img_URL','Auction_Type','Item_Name','Lot_No', 'URL', 'Auctioneer','imageName'])
        lengthOfDataFrame= pd.DataFrame(data, columns=['Img_URL','Auction_Type','Item_Name','Lot_No', 'URL', 'Auctioneer','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'bidbrown.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['AuctionDate','Location','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf
            datadf.to_csv(os.path.join(processeddataFloderpath,'bidbrown.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]            