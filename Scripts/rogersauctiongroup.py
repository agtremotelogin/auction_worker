import os
import time
import sys
#os.chdir(r'C:\DataExtraction\Allsurpluse')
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
import configparser
config = configparser.RawConfigParser()
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars
def rogersauctiongroup(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)			
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"a[id='bw_location']").text            
        except:
            Location='N/A'        
     
        return pd.Series([Location])	
    driver.get('https://www.rogersauctiongroup.com/auctions/search')
    time.sleep(15)
    driver.find_element(By.NAME, "keywords").send_keys(keyword)
    time.sleep(5)	
    driver.find_element(By.CSS_SELECTOR, "button[class='btn btn-default']").click()
    time.sleep(5)
    totalnoofitemsonsite = ''
    try:
        totalnoofitemsonsite=int(driver.find_element(By.CSS_SELECTOR,"div[class='alert alert-info rounded']").text.split('results')[0])
    except:
        totalnoofitemsonsite = 0
    print(totalnoofitemsonsite)
    if totalnoofitemsonsite==0:
        loops=0            
    else:
        loops=int(totalnoofitemsonsite/10)+1
    print(loops)            
    data=[]
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)       
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='row blog blog-medium margin-bottom-40']"):
            actions.move_to_element(prod).perform()        
            Lot_No=prod.find_element(By.CSS_SELECTOR, "div[class='col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME, 'a').get_attribute('href').split('item=')[1].strip()
            print(Lot_No)
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME,'a').text)+"\""
            print(Item_Name)
            Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "div[class='col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME, 'div').text)+"\""	
            print(Description)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='img-responsive img-bordered ls-is-cached lazyloaded']").get_attribute('src')
                print(Img_URL)			
            except:
                Img_URL=''
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME,'a').get_attribute('href')
            print(URL)
            Auctioneer='rogersauctiongroup'
            Auction_Type='For Auction'
            AuctionDate=""
            try:
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"ul[class='list-unstyled blog-info']").find_element(By.TAG_NAME,'strong').text.split('@')[0]
                print(AuctionDate)
            except:
                AuctionDate='N/A'      
            data.append([Lot_No,Item_Name,Description,Auction_Type,Auctioneer,AuctionDate,Img_URL,URL])
        try:
            driver.find_element(By.CSS_SELECTOR,"a[title='Next page']").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auction_Type','Auctioneer','AuctionDate','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auction_Type','Auctioneer','AuctionDate','Img_URL','URL'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'rogersauctiongroup_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'rogersauctiongroup_'+keyword+'.csv'),index=False)
            driver.close() 
    return [len(lengthOfDataFrame),len(FinalInsertedCount)] 