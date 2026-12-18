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
def auctionmasters(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"a[id='bw_location']").text
            print(Location)
        except:
            Location=''        
                               
        return pd.Series([Location])
    driver.get("https://www.auctionmasters.com/auctions/search/eyJyZXN1bHRfcGFnZSI6ImF1Y3Rpb25zXC9zZWFyY2gifQ")
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[name='keywords']").send_keys(keyword) 
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"button[class='btn-u btn-block rounded']").click()
    time.sleep(5)
    totalNoOfItemsOnSite=int(driver.find_element(By.XPATH,"//li[@class='active']/a").text)    
    data=[]
    if totalNoOfItemsOnSite==0:
        loops=0	
    else:         
        loop=True       
        while loop:
            actions = ActionChains(driver)        
            for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='col-lg-4 col-md-6 col-sm-6 col-xs-12']"):
                actions.move_to_element(prod).perform()
                try:
                    Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='owl-item active']").find_element(By.TAG_NAME,"img").get_attribute('src')
                    print(Img_URL)
                except:
                    Img_URL=""
                URL=prod.find_element(By.CSS_SELECTOR,"div[class='col-md-12 col-sm-12 col-xs-12']").find_element(By.TAG_NAME, 'a').get_attribute('href')
                print(URL)
                Lot_No=URL.split('=')[1] 
                print(Lot_No)                 
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='col-md-12 col-sm-12 col-xs-12']").find_element(By.TAG_NAME, 'a').text)+"\""
                Auction_Type="For Auction"
                Auctioneer='auctionmasters'            
                try:
                    AuctionDate = prod.find_element(By.CSS_SELECTOR,"ul[class='list-unstyled']").find_element(By.TAG_NAME, 'strong').text.split('@')[0]
                    print(AuctionDate)                
                except:
                    AuctionDate = ""
                try:
                    Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='col-md-12 col-sm-12 col-xs-12']").find_element(By.CSS_SELECTOR,"div[class='margin-bottom-10']").text)+"\""
                    print(Description)
                except:
                    Description=''
                try:
                    imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
                except:
                    imageName='Not available'                   
                data.append([Img_URL,URL,Item_Name,Auction_Type,Auctioneer,AuctionDate,Description,Lot_No,imageName])
            try:
                driver.find_element(By.XPATH,"//ul[@class='pagination']/li[last()]/a").click()
                time.sleep(5)
            except:
                loop = False
            
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Auctioneer','AuctionDate','Description','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Auctioneer','AuctionDate','Description','Lot_No','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'auctionmasters_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Location']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf          
            datadf.to_csv(os.path.join(processeddataFloderpath,'auctionmasters_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    