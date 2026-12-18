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
from filterScripts import filterdataframe,removeSpecialChars
def taylorandmartin(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)			
        try:
            Location=driver.find_element_by_xpath("//dt[contains(text(), 'Location')]").find_element_by_xpath('..').text.strip()
            print(Location)
        except:
            Location='N/A'        
        try:
            AuctionDate=driver.find_element_by_xpath("//dt[contains(text(), 'Date')]").find_element_by_xpath('..').text.strip()
            print(AuctionDate)			
        except:
            AuctionDate='N/A'                        
        return pd.Series([Location,AuctionDate])	
    driver.get('https://www.taylorandmartin.com/')
    time.sleep(15)
    driver.find_element_by_name("SearchText").send_keys(keyword)
    time.sleep(5)	
    driver.find_element_by_css_selector("button[class='btn btn-search']").click()
    time.sleep(15)    
    totalnoofitemsonsite=int(driver.find_element_by_css_selector("span[class='result-count']").text.strip())
    print(totalnoofitemsonsite)
    if totalnoofitemsonsite==0:
        loops=0            
    else:
        loops=int(totalnoofitemsonsite/24)+1
    print(loops)            
    data=[]
    for lo in range(loops):
        #actions = ActionChains(driver)
        time.sleep(2)	
        print(len(driver.find_elements_by_css_selector("div[class='equipment prebid']")))
        for prod in driver.find_elements_by_css_selector("div[class='equipment prebid']"):
            #actions.move_to_element(prod).perform()
            Lot_No=prod.find_elements_by_css_selector("dd[class='eq-value']")[0].text.strip()
            print(Lot_No)
            Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='equipment-body']").find_element_by_tag_name('a').text)+"\""
            print(Item_Name)
            Description="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='equipment-body']").find_element_by_tag_name('a').text)+"\""			
            try:
                Img_URL=prod.find_element_by_css_selector("div[class='equipment-header']").find_element_by_tag_name('img').get_attribute('src')
                print(Img_URL)			
            except:
                Img_URL=''
            URL=prod.find_element_by_css_selector("div[class='equipment-body']").find_element_by_tag_name('a').get_attribute('href')
            print(URL)		
            Auctioneer='taylorandmartin'
            Auction_Type='For Auction'
            data.append([Lot_No,Item_Name,Description,Auction_Type,Auctioneer,Img_URL,URL])
        try:
            driver.find_element_by_css_selector("button[class='btn btn-next']").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No','Item_Name','Description','Auction_Type','Auctioneer','Img_URL','URL'])
        lengthOfDataFrame= pd.DataFrame(data, columns=['Lot_No','Item_Name','Description','Auction_Type','Auctioneer','Img_URL','URL'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'taylorandmartin_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'taylorandmartin_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]            
