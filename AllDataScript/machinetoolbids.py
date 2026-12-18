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
def machinetoolbids(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(5)        
        try:
            Description ="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='panel-body description']").text)+"\""
            print(Description)
        except:
            Description=''
        try:
            Lot_No =driver.find_element(By.XPATH,"//div[@class='detail__next-prev-lot']/span").text.split('#')[1].strip()
            print(Lot_No)
        except:
            Lot_No=''
        try:
            Location =driver.find_element(By.CSS_SELECTOR,"div[class='detail__field-value']").text
            print(Location)
        except:
            Location=''
        try:
            AuctionDate =driver.find_element(By.CSS_SELECTOR,"span[class='awe-rt-endingDTTM']").text
            print(AuctionDate)
        except:
            AuctionDate=''            
        
        return pd.Series([Description,Lot_No,Location,AuctionDate])
    driver.get("https://auctions.machinetoolbids.com/Browse")
    time.sleep(10)
    
    loopNoOfTime=int(driver.find_element(By.XPATH,"/html/body/main/div/div[2]/div[1]/div[1]/ul/li[1]/a/div/span/span").text.strip())
    print(loopNoOfTime)    
    data=[]
    if loopNoOfTime==0:
        loops = 0
    else:
        loops=1
        for lo in range(loops):        
            for prod in driver.find_element(By.CSS_SELECTOR,"div[class='col-xs-12 col-md-9']").find_elements(By.TAG_NAME,"section"):
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='img-responsive prod-img']").get_attribute('src')
                print(Img_URL)
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='title inlinebidding']").find_element(By.TAG_NAME,"a").get_attribute('href'))
                print(URL)                
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='title inlinebidding']").find_element(By.TAG_NAME,"a").text)+"\""
                print(Item_Name)            
                Auction_Type="For Auction"
                Auctioneer='machinetoolbids'            
                if URL !='Available':
                    data.append([Img_URL,URL,Item_Name,Auction_Type,Auctioneer])
                else:
                    pass                
            try:
                driver.find_element(By.XPATH,"//div[@class='search-nav-control']//div[2]//li[last()]/a").click()
                time.sleep(5)
            except:
                pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Auctioneer'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Auctioneer'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','Lot_No','Location','AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    