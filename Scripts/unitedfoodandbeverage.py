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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def unitedfoodandbeverage(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(5)        
        try:
            Description ="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='tab-description']").find_element(By.TAG_NAME,"p").text)+"\""
            print(Description)
        except:
            Description="" 
       
        return pd.Series([Description])
    driver.get("https://www.unitedfoodandbeverage.com/?s=")
    time.sleep(10)
    driver.find_elements(By.CSS_SELECTOR,"input[id='s']")[1].send_keys(keyword,Keys.ENTER)
    time.sleep(10)
    data=[]    
    loops=True
    while loops:
        if driver.find_elements(By.CSS_SELECTOR,"div[class='col-sm-6 col-lg-6 blog-isotope-item kl-blog-column']"): 
            for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='col-sm-6 col-lg-6 blog-isotope-item kl-blog-column']"):
                try:
                    Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='zn_post_image kl-blog-post-image']").find_element(By.TAG_NAME,'img').get_attribute('src')
                    print(Img_URL)
                except:
                    Img_URL=''                
                URL=prod.find_element(By.CSS_SELECTOR,"h3[class='itemTitle kl-blog-item-title']").find_element(By.TAG_NAME,"a").get_attribute('href')
                print(URL)
                try:                
                    Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='itemTitle kl-blog-item-title']").find_element(By.TAG_NAME,"a").text)+"\""
                    print(Item_Name)
                except:
                    Item_Name=''                
                Auction_Type="For Sale"
                try:
                    AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[class='catItemDateCreated kl-blog-item-date updated']").text
                    print(AuctionDate)
                except:
                    AuctionDate='00/00/0000'
                try:
                    Auctioneer=prod.find_element(By.CSS_SELECTOR,"span[class='catItemAuthor kl-blog-item-author']").find_element(By.TAG_NAME,"a").text
                    print(Auctioneer)
                except:                
                    Auctioneer='unitedfoodandbeverage'            
                Lot_No='N/A'
                Location='US'
                try:
                    imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
                except:
                    imageName='Not available'
                data.append([Img_URL,URL,Item_Name,Auction_Type,Auctioneer,AuctionDate,Lot_No,Location,imageName])
            try:
                driver.find_element(By.XPATH,"//li[@class='pagination-item pagination-item-next pagination-next']/a").click()
                time.sleep(10)
            except:
                loops=False 
        else:
            loops=False        
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Auctioneer','AuctionDate','Lot_No','Location','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Auctioneer','AuctionDate','Lot_No','Location','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'unitedfoodandbeverage_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf            
            datadf.to_csv(os.path.join(processeddataFloderpath,'unitedfoodandbeverage_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    