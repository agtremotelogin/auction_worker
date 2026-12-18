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
def aucto(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        print("URL",URL)
        try:
            driver.get(URL)
        except:
            try:
                driver.get(URL)
            except:
                pass
        try:
            WebDriverWait(driver, 59).until(expected_conditions.presence_of_element_located((By.ID, "bidding-log-tab"))) 
        except:
            time.sleep(10)
        try:
            driver.find_element(By.CSS_SELECTOR,"button[class='leadinModal-close']").click()
            time.sleep(2)            
        except:
            pass         
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.XPATH,"//span[contains(text(), 'Description:')]").find_element(By.XPATH,"..").text)+"\""
        except:
            Description='N/A'
        Auction_Type='For Auction'
        try:
            Img_URL=driver.find_element(By.CSS_SELECTOR,"div[class='ug-item-wrapper']").find_element(By.TAG_NAME,'img').get_attribute('src')
        except:
            Img_URL='N/A'               
        try:
            Location=driver.find_element(By.XPATH,"//span[contains(text(), 'Item Location:')]").find_element(By.XPATH,"..").text.split(':')[1].strip()
        except:
            Location='N/A'                    
        return pd.Series([Description,Auction_Type,Img_URL,Location])
    
    driver.get("https://www.aucto.com/lots?page=1&items_per_page=20")   
    time.sleep(10)  
    time.sleep(5)
    
    if len(driver.find_element(By.CSS_SELECTOR,"div[class='row lot-list']").find_elements(By.CSS_SELECTOR,"div[class='col-xs-12 col-sm-6']")[:-1])==0:
        driver.close()
    else:
        data=[]
        loopNoOfTime=True
        print(len(driver.find_element(By.CSS_SELECTOR,"div[class='row lot-list']").find_elements(By.CSS_SELECTOR,"div[class='col-xs-12 col-sm-6']")[:-1]))
        while loopNoOfTime:
            for prod in driver.find_element(By.CSS_SELECTOR,"div[class='row lot-list']").find_elements(By.CSS_SELECTOR,"div[class='col-xs-12 col-sm-6']")[:-1]:
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='lot-title display-2line']").text)+"\""
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='lot-box']").find_element(By.TAG_NAME, "a").get_attribute('href'))
                Lot_No=URL[-7:]
                AuctionDate=""
                try:
                    AuctionDayRaw=driver.find_element(By.CSS_SELECTOR,"div[class='timer']").text.split(':')[1].strip().split(' ')[0]
                    currentDate=datetime.today()
                    futuredate=currentDate + timedelta(days=int(AuctionDayRaw))
                    print(futuredate)
                    date_time_str=str(futuredate).split(' ')[0]
                    print(date_time_str)
                    AuctionDate = datetime.strptime(date_time_str, '%Y-%m-%d').strftime('%m/%d/%Y')
                    print ("The date is", AuctionDate)
                except:
                    AuctionDate=driver.find_element(By.CSS_SELECTOR,"div[class='timer']").text
                Auctioneer='Aucto'
                if URL !='Available':  
                    data.append([Lot_No,Item_Name,URL,AuctionDate,Auctioneer])
                else:
                    pass                
            try:
                driver.find_element(By.CSS_SELECTOR,"a[aria-label='Next']").click()
            except:
                loopNoOfTime=False
				
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','URL','AuctionDate','Auctioneer'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','URL','AuctionDate','Auctioneer'])       
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','Auction_Type','Img_URL','Location']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 