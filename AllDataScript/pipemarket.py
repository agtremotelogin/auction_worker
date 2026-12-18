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
def pipemarket(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()   
    def getdescription(url):
        driver.get(url)
        time.sleep(2)
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='tab-pane active hidden-xs']").text.strip())+"\""
            print(Description)
        except:
            Description=""
        	
        return pd.Series([Description]) 
    
    driver.get("https://pipemarket.com/newtaxonomysearch?pt_option=10")
    time.sleep(10)    
    if driver.find_elements(By.CSS_SELECTOR,"div[class='col-xs-12 col-md-4 col-sm-6 col-lg-3 padlr7 bidsection']"):
        loops=1
        print(loops)
    else:
        loops=0
        print(loops)        
    
    data=[]
    for loop in range(loops):
        for item in driver.find_elements(By.CSS_SELECTOR,"div[class='col-xs-12 col-md-4 col-sm-6 col-lg-3 padlr7 bidsection']"):
            try:        
                Lot_No=item.find_element(By.CSS_SELECTOR,"div[class='thumb-top-txt']").find_element(By.TAG_NAME,"div").text.split(":")[1].strip()
                print(Lot_No)
            except:
                Lot_No=''             
            URL=uniqueLotNo(item.find_element(By.CSS_SELECTOR,"div[class='pull-right text-right daw-wrap']").find_element(By.TAG_NAME,"a").get_attribute('href'))
            print(URL)
            try:
                Img_URL=item.find_element(By.CSS_SELECTOR,"div[class='pro-img-div']").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL=''            
            Item_Name="\""+removeSpecialChars(item.find_element(By.CSS_SELECTOR,"span[class='fs-20 thisbigtitle']").text.strip())+"\""
            print(Item_Name)           
            try:
                AuctionDate =item.find_element(By.CSS_SELECTOR,"div[id^='date_end']").text.split('End date')[1].split()[0].strip()
                print(AuctionDate)
            except:
                AuctionDate = '00/00/0000'            
            try:
                Location=item.find_element(By.CSS_SELECTOR,"div[class='loc-endt clearfix mh-auto']").find_element(By.TAG_NAME,"div").text.split('Location')[1].strip()
                print(Location)
            except:
                Location='USA'            
            Auction_Type='For Auction'
            Auctioneer='pipemarket'
            print(".....................")
            if URL !='Available':
                data.append([Lot_No,URL,Img_URL,Item_Name,AuctionDate,Auction_Type,Auctioneer,Location])
            else:
                pass                 
       
            
    if loops==0:
        driver.close()       
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','AuctionDate','Auction_Type','Auctioneer','Location'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','AuctionDate','Auction_Type','Auctioneer','Location'])		
        # datadf.to_csv(os.path.join(rawdataFloderpath,'pipemarket_'+keyword+'.csv'),index=False)
        # datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No','Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf
            #datadf.to_csv(os.path.join(processeddataFloderpath,'pipemarket_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]  			