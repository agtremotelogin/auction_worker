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
def northstateauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)       
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"a[id='aucaddress']").text        
        except:
            Location='N/A'            
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.ID,"details-description").text)+"\""
        except:
            Description='N/A'                    
        return pd.Series([Location,Description])
    driver.get("https://www.northstateauctions.com/items/page/1")
    time.sleep(5)
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"fieldset[class='pager']").find_elements(By.TAG_NAME,'div')[0].text.split('of')[1])
    loopNoOfTime=int(totalNoOfItemsOnSite)
    data=[]
    for lo in range(loopNoOfTime):        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[itemtype='http://schema.org/Offer']"):
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[itemprop='image']").get_attribute('src')
            except:
                Img_URL="https://www.northstateauctions.com/images/blank.png"
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"a[class='item_title']").get_attribute('href'))
            Lot_No=prod.find_element(By.CSS_SELECTOR,"a[itemprop='url']").text.split("#")[1]
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"b[itemprop='name']").text)+"\""
            Auction_Type="For Auction"
            Auctioneer="northstateauctions"
            try:
                AuctionDate = prod.find_element(By.XPATH,"//dl/dd").text     
            except:
                AuctionDate = "Sold"
            if URL !='Available': 
                data.append([Img_URL,URL,Lot_No,Item_Name,Auction_Type,Auctioneer,AuctionDate])
            else:
                pass            
        try:
            driver.find_element(By.LINK_TEXT,"Next Page").click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Lot_No','Item_Name','Auction_Type','Auctioneer','AuctionDate'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Lot_No','Item_Name','Auction_Type','Auctioneer','AuctionDate'])        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Location','Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    