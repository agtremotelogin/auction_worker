import os
import time
from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import pandas as pd
import re
from selenium.webdriver.common.action_chains import ActionChains
import numpy as np
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from datetime import datetime
from datetime import date
import glob
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
options = Options()
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from path import Path
import logging
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars
def platinummachines(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    ##########################################################################
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"div[class='address']").text
        except: 
            Location="N/A" 
        print(Location)
        try:
            Img_URL = driver.find_element(By.CSS_SELECTOR,"div[class='main-image-container']").find_element(By.TAG_NAME,'img').get_attribute('src')
            print("img1",Img_URL)
        except:					
            Img_URL = "N/A"			
        return pd.Series([Location,Img_URL])
    
    ##########################################################################
    driver.get("https://platinummachines.com/auctions")
    time.sleep(10)
    driver.find_elements(By.CSS_SELECTOR,"input[name='search']")[1].send_keys(keyword)
    time.sleep(2)	
    driver.find_element(By.CSS_SELECTOR,"span[class='input-group-text rounded-0 border-0 text-white']").click()
    time.sleep(5)
    loops=""
    if driver.find_elements(By.XPATH,"//div[contains(text(), 'There are no results to display for the selected filters/search.')]"):
        totalNoOfItemsInPage=0
        loops=0
    else:
        data=[]
        loop=True
        while loop:
            noofprod1 = len(driver.find_elements(By.CSS_SELECTOR,"div[class='cell section-margin-sm']"))
            print(noofprod1)
            for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='cell section-margin-sm']"):
                Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='skiptranslate']").find_element(By.TAG_NAME,'a').text.strip())+"\""
                print(Item_Name)			
                try:
                    Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='description']").text.strip())+"\""
                except:				
                    Description = ""      
                print(Description)
                Auctioneer = "platinummachines"
                Auction_Type ="For Sale"
                URL = prod.find_element(By.CSS_SELECTOR,"h3[class='skiptranslate']").find_element(By.TAG_NAME,'a').get_attribute('href')
                print("URL1",URL)
                try:
                    AuctionDate = prod.find_element(By.CSS_SELECTOR,"div[class='condition']").text
                    #print("Lot_No1",Lot_No)
                except:				
                    AuctionDate ="N/A"				
                try:
                    Lot_No = prod.find_element(By.CSS_SELECTOR,"div[class='stock-number']").text.split(':')[1]
                    #print("Lot_No1",Lot_No)
                except:				
                    Lot_No ="N/A" 
                print(Lot_No)				
                data.append([Lot_No, Item_Name, Description, AuctionDate, Auction_Type, Auctioneer, URL])
            try:
                driver.find_element(By.CSS_SELECTOR,"li[class='VuePagination__pagination-item  VuePagination__pagination-item-next-page page-item']").find_element(By.TAG_NAME,'a').click()
                time.sleep(5)
            except:
                loop=False
                pass                
				
    if loops==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL'])		
        datadf.to_csv(os.path.join(rawdataFloderpath,'platinummachines_'+keyword+'.csv'),index=False)        
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:   
            datadf[['Location','Img_URL']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'platinummachines_'+keyword+'.csv'),index=False)
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
