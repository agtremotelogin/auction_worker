import os
import time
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
def apexauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
        
    driver.get("https://www.apexauctions.com/auction/#!/marketplace?ic=24&loc=&open=true")
    time.sleep(10)
    time.sleep(10)
    time.sleep(10)
    try:    
        totalNoOfItemsOnSite=int(driver.find_elements(By.XPATH,"//li[@class='pagination__text disabled']/span")[0].text.split('of ')[1])
        loopNoOfTime=int(totalNoOfItemsOnSite/24)+1
    except:
            try:
                totalNoOfItemsOnSite=int(driver.find_element(By.XPATH,"//h5[@class='auction__results-count text-muted']").text.split()[1])
                loopNoOfTime=int(totalNoOfItemsOnSite/24)+1
            except:
                loopNoOfTime=0
            
    
    data=[]
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='timed-listing--grid-layout col-md-4 col-sm-6 col-xs-12']"):
            try:
                Img_URL=prod.find_element(By.XPATH,"img[class^='img-responsive']").get_attribute('srcset').split()[0]
                print(Img_URL)
            except:
                Img_URL=''            
            try:
                Lot_No=prod.find_element(By.CSS_SELECTOR,"span[class='lot__number label label-primary']").text.split()[1].strip()
                print(Lot_No)
            except:
                Lot_No = ''
            try:    
                Location=prod.find_element(By.CSS_SELECTOR,"span[class='lot__number label label-primary']").find_element(By.TAG_NAME,'img').get_attribute('title')
                print(Location)
            except:
                Location = ''
            try:    
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[class='listing-card__countdown listing-card__countdown--date']").text[5:-10]
                print(AuctionDate)
            except:
                AuctionDate = ''
            try:    
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"strong[class='lot__info--title']").text)+"\""
                print(Item_Name)
            except:
                Item_Name = ''
            try:    
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"strong[class='lot__info--title']").find_element(By.TAG_NAME,'a').get_attribute('href'))
                print(URL)
            except:
                URL = ''
            try:    
                Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h6[class='text-muted lot__info--summary']").text)+"\""
                print(Description)
            except:
                Description = ''
            
            Auction_Type="For Auction"
            Auctioneer="apexauctions"
            if URL !='Available':
                data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
            else:
                pass
        try:
            driver.find_elements(By.XPATH,"//li[@class='pagination__next']/a")[0].click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]