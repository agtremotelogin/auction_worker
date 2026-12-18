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
def cyberauctions(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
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
    driver.get('https://cyberauctions.com/Lots.php?keyw=&return_url=Buying.php&return_url_npg=&aid=&type=name#_')
    time.sleep(10)    
    if driver.find_elements(By.XPATH,"//p[contains(text(), 'We are unable to find any product that match your search')]"):
        loops=0            
    else:
        totalnoofitemsonsite=int(driver.find_element(By.XPATH,"//ul[@class='pagination pagination-sm']/li[last()-4]/a").text)
        print(totalnoofitemsonsite)	
        loops=int(totalnoofitemsonsite)        
    data=[]  
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='panel panel-default item-column mr-b']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='f-14 fr-12']").find_element(By.TAG_NAME,"span").text)+"\""
            #print(Item_Name)                     
            try:			
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='pn-r panel-image']").find_element(By.TAG_NAME,'img').get_attribute('src')
                #print(Img_URL)
            except:
                Img_URL="N/A"
            print(Img_URL)			
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='pn-r panel-image']").find_element(By.TAG_NAME,"a").get_attribute('href'))
            Lot_No=URL.split('?id=')[1].split('&aid=')[0]
            Auction_Type = 'For Auction'
            if URL !='Available':   
                data.append([Item_Name,Lot_No,Auction_Type,Img_URL,URL])
            else:
                pass            
        driver.find_element(By.XPATH,"//ul[@class='pagination pagination-sm']/li[last()-3]/a").click()
        time.sleep(10)
        
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Lot_No','Auction_Type','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Lot_No','Auction_Type','Img_URL','URL'])        
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate','Auctioneer','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
