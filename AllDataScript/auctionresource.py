import os
import time
#os.chdir(r'C:\DataExtraction\Orbitbid')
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
from datetime import timedelta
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
def auctionresource(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No=driver.find_element(By.XPATH,"//h4[contains(text(), 'Lot #')]").text
            
        except:
            Lot_No=""
        
        try:
            Auctioneer=driver.find_element(By.CSS_SELECTOR,"h3[class='section-title text-center no-mt mb-2']").text
        except:
            Auctioneer=""
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"i[class='zmdi zmdi-pin']").find_element_by_xpath('..').find_element_by_xpath('..').text
        except:
            Location=""
                        
        return pd.Series([Lot_No,Auctioneer,Location])
    
    driver.get("https://auctionresource.com/Search?q=")
    time.sleep(5)
    
    data=[]
    loop=True
    while loop:
        if driver.find_elements(By.XPATH,"//strong[contains(text(), 'No Auction, Auctioneer or Auction Catalog Matches Found')]"):
            pass
        else:
            for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='card']")[2:]:
                try:
                    Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='img-responsive']").get_attribute('src')
                except:
                    Img_URL="No Photos Available"
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='no-mt hidden-xs text-ellipsis']").find_element(By.TAG_NAME,'a').text)+"\""
                Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='no-mt hidden-xs text-ellipsis']").find_element(By.TAG_NAME,'a').text)+"\""
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"h3[class='no-mt hidden-xs text-ellipsis']").find_element(By.TAG_NAME,'a').get_attribute('href'))
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"div[class='text-right hidden-xs']").text.split('\n')[0]
                Auction_Type='For Auction'
                if URL !='Available':
                    data.append([Img_URL,Item_Name,Description,URL,AuctionDate,Auction_Type])
                else:
                    pass                
        
        try:
            driver.find_element(By.LINK_TEXT,'Next').click()
            time.sleep(2)
        except:
            loop=False
            
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','Item_Name','Description','URL','AuctionDate','Auction_Type'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','Item_Name','Description','URL','AuctionDate','Auction_Type'])       
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Lot_No','Auctioneer','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 