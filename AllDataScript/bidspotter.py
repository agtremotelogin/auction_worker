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
def bidspotter(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(3)        
        try: 
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='ui bottom attached active tab segment']").text)+"\""
            print("First",Description) 
        except:
            Description= ""            
        return pd.Series([Description])    
    driver.get("https://www.bidspotter.com/en-us/search-results?searchterm=")    
    time.sleep(5)
    try:
        loopNoOfTime=int(driver.find_elements(By.XPATH,"//ul[@class='pagination-content']/li[last()-1]/a")[0].text)
    except:
        loopNoOfTime=0   
    print(loopNoOfTime)
    data=[]    
    for lo in range(loopNoOfTime):
        actions = ActionChains(driver)
        time.sleep(5)        
        for prod in driver.find_elements(By.CSS_SELECTOR,"article[class^='panel item ']"):            
            Img_URL=prod.find_element(By.TAG_NAME,"img").get_attribute('src')
            print(Img_URL)
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"span[class='lot-title']").text)+"\""
            if (Item_Name==''):
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='lot-header']").find_element(By.TAG_NAME,"a").text)+"\""
            else:
                pass
            print(Item_Name)            
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='lot-header']").find_element(By.TAG_NAME,"a").get_attribute('href'))
            print(URL)
            Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='byline client-url']").text
            print(Auctioneer)
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"span[class='lotlocation']").text.split("Location:")[1].strip()
            except:
                Location="N/A"         
            print(Location)
            Auction_Type="Not Available"
            if URL !='Available':             
                Lot_No = URL.split('lot-')[1]
                print(Lot_No)
            else:
                Lot_No =""             
            try:
                timeout=prod.find_element(By.CSS_SELECTOR,"div[class^='date countdown auctionCatalogueData']").text
                if 'Ends in' in timeout:
                    AuctionDate=str(datetime.now() + timedelta(hours=int(timeout.split('in')[1].split()[0][:-1]))).split()[0]
                else:
                    try:
                        AuctionDate=timeout.split(":")[1].strip()
                    except:
                        AuctionDate=timeout.split("opens")[1].strip()     
            except:
                try:
                    AuctionDate=prod.find_element(By.CSS_SELECTOR,"div[class^='date']").text.split(":")[1].strip()
                except:
                    AuctionDate=str(datetime.now()).split()[0]
            print(AuctionDate)
            if URL !='Available':  
                data.append([Item_Name,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,Lot_No])
            else:
                pass           
        try:
            driver.find_element(By.CSS_SELECTOR,"div[class='next-page']").click()
        except:
            try:
                if(lo<loopNoOfTime):
                    driver.get("https://www.bidspotter.com/en-us/search-results?searchterm=&page="+str(lo+2))
                    time.sleep(5)
                else: 
                    pass               
            except:
                 pass           
    if loopNoOfTime==0:
        pass
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','Lot_No'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','Lot_No'])      
        if len(datadf)==0:
            driver.close()
        else: 
            datadf[['Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
        
    