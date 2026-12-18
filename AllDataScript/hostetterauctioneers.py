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
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def hostetterauctioneers(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)        	
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='content ins_cnt description-info-content']").text.split('\n')[0])+"\""
            print(Description)
        except:
            try:		
                Description="\""+removeSpecialChars(driver.find_element(By.XPATH,"//*[@id='lot-details-desc-info']/section/div/p").text)+"\""
                print(Description)
            except:	
                Description='N/A'
        driver.find_element(By.CSS_SELECTOR,"a[class='aucinfo']").click()
        time.sleep(2)
        try:
            Location=driver.find_element(By.XPATH,"//div[contains(text(), 'Where')]").find_element(By.XPATH,'..').text.strip()
            print(Location)
        except:
            try:		
                Location=driver.find_element(By.CSS_SELECTOR,"p[class='mb-0 handCursor']").text.strip()
            except:		
                Location='N/A'			
        try:
            AuctionDateText=driver.find_element(By.XPATH,"//div[contains(text(), 'When')]").find_element(By.XPATH,'..').text.split('when')[1].strip().split(',')[0]
            Day=''.join(filter(lambda i: i.isdigit(),AuctionDateText))
            Month=AuctionDateText.split()[0]
            dt=date.today()
            auctionDateRaw=str(Month) +' '+ str(Day) +' '+str(dt.year)
            AuctionDate =""
            try:
                AuctionDate = datetime.strptime(auctionDateRaw, '%B %d %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate = datetime.strptime(auctionDateRaw, '%b %d %Y').strftime('%m/%d/%Y')
            print ("The date is", AuctionDate)	
        except:
            try:		
                AuctionDateText1=driver.find_element(By.CSS_SELECTOR,"p[class='mb-1 catalog-date-time']").text.split(',')[0].strip()
                dt=date.today()
                auctionDateRaw=str(AuctionDateText1)+' '+str(dt.year)
                AuctionDate =""
                try:
                    AuctionDate = datetime.strptime(auctionDateRaw, '%B %d %Y').strftime('%m/%d/%Y')
                except:
                    AuctionDate = datetime.strptime(auctionDateRaw, '%b %d %Y').strftime('%m/%d/%Y')
                print ("The date is", AuctionDate)                
            except:		
                AuctionDate='N/A'	                       
        return pd.Series([Location,AuctionDate,Description])	
    driver.get('https://www.hostetterauctioneers.com/search/lots/all-sales/ending-soon/all-categories/all-locations')
    time.sleep(10) 
    try:
        driver.find_element(By.CSS_SELECTOR,"button[class='ctct-popup-close js-popup-close']").click()            
    except:
        pass  
    time.sleep(2)        
    driver.find_element(By.ID,"navbar-desktop-search-input").send_keys(keyword)
    time.sleep(5)	
    driver.find_element(By.CSS_SELECTOR,"button[class='input-group-text']").click()
    time.sleep(10)    
    totalnoofitemsonsite=int(driver.find_element(By.CSS_SELECTOR,"p[class='small mb-1']").text.split()[0])    
    if totalnoofitemsonsite==0:
        loops=0            
    else:
        loops=int(totalnoofitemsonsite/48)+1
    print(loops)            
    data=[]    
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='card lot-tile  ']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"a[class='card-title']").find_element(By.TAG_NAME,'h3').text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='card-img-top']").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='card-body']").find_element(By.TAG_NAME,'a').get_attribute('href'))
            print(URL)
            Lot_No=URL.split('lot/')[1].split('?')[0]
            Auctioneer='hostetterauctioneers'
            Auction_Type = 'For Auction'
            if URL !='Available':
                data.append([Lot_No,Item_Name,Auctioneer,Auction_Type,Img_URL,URL])
            else:
                pass            
        try:
            actions = ActionChains(driver)
            actions.move_to_element(driver.find_element(By.LINK_TEXT,str(lo+2))).perform()
            driver.find_element(By.LINK_TEXT,str(lo+2)).click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'hostetterauctioneers_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)        
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf 
            datadf.to_csv(os.path.join(processeddataFloderpath,'hostetterauctioneers_'+keyword+'.csv'),index=False)            
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
        