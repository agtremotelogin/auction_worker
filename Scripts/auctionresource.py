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

from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def auctionresource(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)        
        try:
            Auctioneer=driver.find_element(By.CSS_SELECTOR,"h3[class='section-title text-center no-mt mb-2']").text
        except:
            Auctioneer=""
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"i[class='zmdi zmdi-pin']").find_element(By.XPATH,'..').find_element(By.XPATH,'..').text
        except:
            Location=""
                        
        return pd.Series([Auctioneer,Location])
    
    driver.get("https://auctionresource.com/")
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[class='search-input search-input-custom ']").send_keys(keyword,Keys.ENTER)
    time.sleep(5)
    data=[]
    loop=True
    while loop:
        if driver.find_elements(By.XPATH,"//strong[contains(text(), 'No Auction, Auctioneer or Auction Catalog Matches Found')]"):
            loop=False
            pass
        else:
            #for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='card']")[2:]:
            for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='col-xs-12 col-sm-4 col-lg-3 lot-result-grid-wrapper']"):
                try:
                    Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='img-responsive']").get_attribute('src')
                    print(Img_URL)
                except:
                    Img_URL=""
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='h4 text-center fw-500']").find_element(By.TAG_NAME,'a').text)+"\""
                Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='h4 text-center fw-500']").find_element(By.TAG_NAME,'a').text)+"\""
                URL=prod.find_element(By.CSS_SELECTOR,"h3[class='h4 text-center fw-500']").find_element(By.TAG_NAME,'a').get_attribute('href')
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"div[class='col-xs-6 font-size-24 font-bold display-flex justify-content-center px-05']").text
                print(AuctionDate)
                try:
                    Auctioneer=driver.find_element(By.CSS_SELECTOR,"div[class='auctioneer-name-location-wrapper col-xs-6 display-flex flex-column align-items-center text-center font-size-sm px-05']").text
                except:
                    Auctioneer=""
                try:
                    Location=driver.find_element(By.CSS_SELECTOR,"div[class='auctioneer-name-location-wrapper col-xs-6 display-flex flex-column align-items-center text-center font-size-sm px-05']").text
                except:
                    Location=""
                Auction_Type='For Auction'
                Lot_No=URL.split('auctions/')[1].split('/')[0]
                try:
                    imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
                except:
                    imageName='Not available'                              
                data.append([Img_URL,Item_Name,Description,URL,AuctionDate,Auction_Type,imageName,Lot_No,Auctioneer,Location])                
            try:
                driver.find_element(By.LINK_TEXT,'Next').click()
                time.sleep(2)
            except:
                loop=False
            
    if len(data)==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','Item_Name','Description','URL','AuctionDate','Auction_Type','imageName','Lot_No','Auctioneer','Location'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','Item_Name','Description','URL','AuctionDate','Auction_Type','imageName','Lot_No','Auctioneer','Location'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'auctionresource_'+keyword+'.csv'),index=False)            
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            #datadf[['Auctioneer','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf           
            datadf.to_csv(os.path.join(processeddataFloderpath,'auctionresource_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 