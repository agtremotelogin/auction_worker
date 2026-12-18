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
def alaskapremierauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    
    driver.get("https://www.alaskapremierauctions.com/auctions/items-search/eyJyZXN1bHRfcGFnZSI6ImF1Y3Rpb25zXC9pdGVtcy1zZWFyY2gifQ")
    time.sleep(5)
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[class='alert alert-info rounded']").text.split()[0])    
    data=[]
    if totalNoOfItemsOnSite==0:
        loops=0	
    else:         
        loop=True        
        while loop:            
            for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='row blog blog-medium margin-bottom-40']"):
                try:
                    Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='col-md-5 col-sm-6 col-xs-12']").find_element(By.TAG_NAME, 'img').get_attribute('src')
                except:
                    Img_URL=""
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='col-md-5 col-sm-6 col-xs-12']").find_element(By.TAG_NAME, 'a').get_attribute('href'))
                Lot_No=URL[-8:]
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME, 'a').text)+"\""
                Auction_Type="For Auction"
                try:
                    Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME,'small').text
                except:
                    Auctioneer='alaskapremierauctions'            
                try:
                    AuctionDate = prod.find_element(By.CSS_SELECTOR,"ul[class='list-unstyled blog-info']").find_element(By.TAG_NAME, 'strong').text
                    print(AuctionDate)                
                except:
                    AuctionDate = ""
                try:
                    Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME, 'div').text)+"\""
                    print(Description)
                except:
                    Description=''
                Location='USA'
                if URL !='Available':                   
                    data.append([Lot_No,Location,Img_URL,URL,Item_Name,Auction_Type,Auctioneer,AuctionDate,Description])
                else:
                    pass
            try:
                driver.find_element(By.CSS_SELECTOR,"a[title='Next page']").click()
                time.sleep(5)
            except:
                loop = False
            
    if totalNoOfItemsOnSite==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Location','Img_URL','URL','Item_Name','Auction_Type','Auctioneer','AuctionDate','Description'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Location','Img_URL','URL','Item_Name','Auction_Type','Auctioneer','AuctionDate','Description'])        
        if len(datadf)==0:
            driver.close()
        else:            
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]
    