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
def cyberauctions(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF): 
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_element(By.XPATH,"//strong[contains(text(), 'Auction:')]").find_element(By.XPATH,'..').text.strip()
            #print("Location",Location)
        except:
            Location="N/A"
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"span[class='countdown-area clearfix']").get_attribute('data-closetime')
            #print(AuctionDate)
        except:
            try:
                AuctionDate=driver.find_element(By.XPATH,"//td[contains(text(), 'Bidding Ends At:')]").find_element(By.XPATH,'..').text.strip()
                #print(AuctionDate)
            except:		
                AuctionDate="N/A"			
        try:
            Auctioneer=driver.find_element(By.XPATH,"//td[contains(text(), 'Seller:')]").find_element(By.XPATH,'..').text.strip()
            #print(Auctioneer)
        except:
            Auctioneer="cyberauctions"
            print(Auctioneer)				
        try:
            Description="\""+removeSpecialChars(find_element(By.CSS_SELECTOR,"p[class='desc']").text)+"\""	
            print(Description)
        except:
            Description=""
        
            #print(Auctioneer)        		
        return pd.Series([Location,AuctionDate,Auctioneer,Description])	
    driver.get('https://cyberauctions.com/')
    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR,"a[class='pl-lr main-header-search-icon']").click()
    time.sleep(3)	
    driver.find_elements(By.NAME,"keyw")[1].send_keys(keyword)
    time.sleep(5)	
    driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-search bg-blue']").click()
    time.sleep(10)
    if driver.find_elements(By.XPATH,"//p[contains(text(), 'We are unable to find any product that match your search')]"):
        loops=0            
    else:
        totalnoofitemsonsite=int(driver.find_element(By.XPATH,"//span[@class='d-nr'][2]").text.split(':')[1].strip())
        print(totalnoofitemsonsite)	
        loops=int(totalnoofitemsonsite/40)+1
    #print(loops)
    #driver.find_element(By.CSS_SELECTOR,"select[class='dynamic_select w-a form-control input-sm']").find_elements_by_tag_name("option")[3].click()	
    #time.sleep(5)    
    data=[]
    #print(len(driver.find_elements_by_css_selector("div[class='large-3 medium-6 columns current-blocks']")))
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='panel panel-default item-column mr-b']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='f-14 fr-12']").find_element(By.TAG_NAME,"span").text)+"\""
            #print(Item_Name) 
            try:
                Lot_No=prod.find_element(By.CSS_SELECTOR,"div[class='f-14 fr-12']").find_element(By.TAG_NAME,"strong").text.split('#:')[1].strip()
            except:
                Lot_No=""            
            try:			
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='pn-r panel-image']").find_element(By.TAG_NAME,'img').get_attribute('src')
                #print(Img_URL)
            except:
                Img_URL="N/A"
            print(Img_URL)			
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='pn-r panel-image']").find_element(By.TAG_NAME,"a").get_attribute('href')
            #print(URL)
            Auction_Type = 'For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Item_Name,Lot_No,Auction_Type,Img_URL,URL,imageName])
        try:    
            driver.find_element(By.XPATH,"//ul[@class='pagination pagination-sm']/li[last()-3]/a").click()
            time.sleep(10)        
        except:
            pass
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Lot_No','Auction_Type','Img_URL','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Lot_No','Auction_Type','Img_URL','URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'cyberauctions_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate','Auctioneer','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'cyberauctions_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
