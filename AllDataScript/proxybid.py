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
def proxybid(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        try:
            Img_URL=driver.find_element(By.CSS_SELECTOR,"div[class='image-gallery-image']").find_element(By.TAG_NAME,"img").get_attribute('src')
            print(Img_URL)
        except:
            Img_URL=''
        try:    
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='description']").find_element(By.CSS_SELECTOR,"span[id='lotDescription']").text)+"\""
            print(Description)
        except:
            Description=''
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"div[class='AuctionLotsList ']").find_element(By.TAG_NAME,"div").text.split('|')[0].strip()
            print(AuctionDate)
        except:
            try:
                AuctionDate=driver.find_element(By.CSS_SELECTOR,"div[class='topContentCenter']").find_element(By.CSS_SELECTOR,"span[id='countdownTimer']").text.strip()
                print(AuctionDate)
            except:
                AuctionDate='00/00/0000'            
           
        return pd.Series([Description,Img_URL,AuctionDate])
        
    urls=["https://www.proxibid.com/for-sale/industrial-machinery-equipment","https://www.proxibid.com/for-sale/heavy-construction-equipment","https://www.proxibid.com/for-sale/farm-equipment-machinery","https://www.proxibid.com/for-sale/commercial-trucks"] 
    data=[]   
    for link in range(len(urls)):
        print(urls[link])
        driver.get(urls[link])
        time.sleep(10)        
        try:
            loops=int(driver.find_element(By.XPATH,"//ul[@class='sc-hknOHE jvUYeB']/li[last()-1]/a").text)
            print(loops)
        except:
            loops=0                   
        for lo in range(loops):
            for prod in driver.find_elements(By.CSS_SELECTOR, "article[class='sc-e222ac2c-0 bLNweL']"):
                try:
                    Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"a[class='sc-e222ac2c-8 dEHnZu']").text)+"\""
                    print(Item_Name) 
                except:
                    Item_Name="N/A"
                try:
                    Location=prod.find_element(By.CSS_SELECTOR,"span[class='sc-eqUAAy kuzZZV sc-e222ac2c-10 cepzgp']").text
                    print(Location)
                except:
                    Location=""
                try:
                    Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='sc-e222ac2c-5 hmvQwc']").find_element(By.TAG_NAME,"a").text.strip()
                    print(Auctioneer)
                except:
                    Auctioneer=''                                
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='sc-e222ac2c-8 dEHnZu']").get_attribute('href'))
                print(URL)
                Lot_No=URL[-8:]
                print(Lot_No)
                Auction_Type='For Auction'
                print("....................................")
                if URL !='Available':                  
                    data.append([Lot_No,Item_Name,Location,Auction_Type,Auctioneer,URL])
                else:
                    pass                
            try:
                driver.find_element(By.XPATH,"//ul[@class='sc-hknOHE jvUYeB']/li[last()]/a").click()
                time.sleep(10)
            except:
                pass        
    
    if(loops==0):
        driver.close()
    else:    
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Location','Auction_Type','Auctioneer','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Location','Auction_Type','Auctioneer','URL'])       
        # datadf.to_csv(os.path.join(rawdataFloderpath,'proxybid_'+keyword+'.csv'),index=False)
        # datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','Img_URL','AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            # datadf.to_csv(os.path.join(processeddataFloderpath,'alexanderauctions_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]
       