import os
import time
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
def repocast(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='row item-attributes item-extra-info']").text)+"\""
            print(Description)
        except:
            Description=''        
        return pd.Series([Description])    
    driver.get("https://bid.repocast.com/lots#YXVjdGlvbltsb2NhdGlvbl09JmF1Y3Rpb25bc3RhdHVzXT11cGNvbWluZyZhdWN0aW9uW3R5cGVdPSZsb3RbY2F0ZWdvcnldPSZsb3RbbG9jYXRpb25dPSZsb3RbbWlsZV9yYWRpdXNdPTI1JmxvdFtzdGF0dXNdPW9wZW4.")
    time.sleep(10)    
    try:
        loopNoOfTime=int(driver.find_elements(By.XPATH,"//ul[@class='pagination pull-right']/li[last()-1]/a")[0].text)        
    except:        
        loopNoOfTime = 0    
    data=[]
    for lo in range(loopNoOfTime):
        #actions = ActionChains(driver)
        time.sleep(5)        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class^='item item-lot item-lot-']"):
            #actions.move_to_element(prod).perform()
            Lot_No=prod.find_element(By.CSS_SELECTOR,"p[class='item-lot-number']").text            
            print(Lot_No)
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"p[class='item-lot-number']").find_element(By.TAG_NAME,'a').get_attribute('href'))
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='item-title']").text)+"\""
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"a[class='btn-location']").text
                print(Location)
            except:
                Location=driver.find_element(By.CSS_SELECTOR,"li[class='item-location']")
            try:    
                Auction=prod.find_element(By.CSS_SELECTOR,"li[class='item-end-time']").find_element(By.TAG_NAME,"span").text
                AuctionDate=Auction.split()[3]
            except:
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"li[class='item-end-time']").find_element(By.TAG_NAME,"span").text
            print(AuctionDate)
            Img_URL=prod.find_element(By.CSS_SELECTOR,"p[class='item-image']").find_element(By.TAG_NAME,'img').get_attribute('src')
            Auctioneer="repocast"
            Auction_Type='For Auction'
            try:
                driver.find_element(By.CSS_SELECTOR,"a[class='btn btn-link']").click()
            except:
                try:
                    driver.find_element(By.CSS_SELECTOR,"i[class='fa fa-times pull-right']").click()
                except:
                    pass
            if URL !='Available':        
                data.append([Lot_No,Item_Name,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
            else:
                pass            
        try:
            driver.find_element(By.CSS_SELECTOR,"i[class='far fa-angle-right']").click()
            time.sleep(5)
            
        except:
            pass
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL'])      
        if len(datadf)==0:
            driver.close()
        else:
            datadf['Description'] = datadf.apply(lambda row:GetDetailsOfItem(row['URL']) , axis = 1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    