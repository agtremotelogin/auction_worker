import os
import time
import sys
#os.chdir(r'C:\DataExtraction\Allsurpluse')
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
import configparser
config = configparser.RawConfigParser()
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def grafeauction(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    time.sleep(5)    
    driver.get('https://www.grafeauction.com/')
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"a[class='main-menu__link main-menu__link--search']").click()
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[class='swal2-input']").send_keys(keyword)
    time.sleep(3)
    driver.find_element(By.CSS_SELECTOR,"button[class='swal2-confirm search-modal__search-button']").click()
    time.sleep(10)
    loops=''
    if len(driver.find_elements(By.CSS_SELECTOR,"div[class='row align-items-center text-center text-sm-left']")):
        loops=2
    else:
        loops=0              
    data=[]
    for lo in range(loops):                
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='row align-items-center text-center text-sm-left']"):           
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h4[class='search-result__title']").text)+"\""
            print(Item_Name)
            try:
                Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='search-result__description']").text)+"\""
                print(Description)
            except:
                Description=''            
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='col-12 col-sm-auto']").find_element(By.TAG_NAME,"img").get_attribute('src')
                print(Img_URL)			
            except:
                Img_URL=''
            URL=prod.find_element(By.CSS_SELECTOR,"h4[class='search-result__title']").find_element(By.TAG_NAME,'a').get_attribute('href')
            print(URL)
            Lot_No=URL.split('lot/')[1]
            print(Lot_No)
            Auctioneer='grafeauction'
            Auction_Type='For Sale'
            Location='PO Box 338 Stewartville, MN 55976'
            try:
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[class='badge badge-success']").text
                print(AuctionDate)
            except:    
                AuctionDate='00/00/0000'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'   
            data.append([Lot_No,Item_Name,Description,Auction_Type,Auctioneer,Img_URL,URL,Location,AuctionDate,imageName])
                   
        try:
            driver.find_elements(By.XPATH,"//button[@aria-label='Go to next page']")[0].click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auction_Type','Auctioneer','Img_URL','URL','Location','AuctionDate','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auction_Type','Auctioneer','Img_URL','URL','Location','AuctionDate','imageName'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'grafeauction_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:           
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FFinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf 		
            datadf.to_csv(os.path.join(processeddataFloderpath,'grafeauction_'+keyword+'.csv'),index=False)
            driver.close() 
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 