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
def auctionsinternational(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        AuctionDateRaw=	""		
        try:
            AuctionDateRaw=driver.find_element(By.XPATH,"""//*[@id="lsidebar"]/div/div[4]/div/div[3]""").text.split('between ')[0].strip().split(',')[1:]        
        except:
            try:
                AuctionDateRaw=driver.find_element(By.XPATH,"""//*[@id="lsidebar"]/div/div[4]/div/div[2]""").text.split('at')[0].strip().split(',')[1:] 
            except:	
                AuctionDateRaw=driver.find_element(By.CSS_SELECTOR,"div[id='lsidebar']").find_element(By.CSS_SELECTOR,"div[style='margin-top:5px;']").text.split('at')[0].strip().split(',')[1:] 
        date_time_str =  ""      
        try:
            date_time_str =  ' '.join(map(str,AuctionDateRaw)).strip()
            print(date_time_str)
        except:
            AuctionDate = AuctionDateRaw         
        try:
            AuctionDate = datetime.strptime(date_time_str, '%B %d %Y').strftime('%m/%d/%Y')
        except:
            AuctionDate = datetime.strptime(date_time_str, '%b %d %Y').strftime('%m/%d/%Y')
        print ("The date is", AuctionDate)		
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"span[itemprop='addressLocality']").text        
        except:
            Location='N/A'            
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.ID,"details-description").text)+"\""
        except:
            Description='N/A'                    
        return pd.Series([AuctionDate,Location,Description])
    driver.get("https://www.auctionsinternational.com/")
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[id='search-string']").send_keys(keyword)
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"button[name='itemsearch']").click()
    time.sleep(5)
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"fieldset[class='pager']").find_elements(By.TAG_NAME,'div')[0].text.split('of')[1])
    loopNoOfTime=int(totalNoOfItemsOnSite)
    data=[]
    for lo in range(loopNoOfTime):        
        for prod in driver.find_element(By.CSS_SELECTOR,"div[class='gallery narrow']").find_elements(By.CSS_SELECTOR,"div[itemtype='http://schema.org/Offer']"):
            Img_URL=prod.find_element(By.CSS_SELECTOR,"img[itemprop='image']").get_attribute('src')
            URL=prod.find_element(By.CSS_SELECTOR,"a[itemprop='url']").get_attribute('href')
            Lot_No=prod.find_element(By.CSS_SELECTOR,"a[itemprop='url']").text.split("#")[1]
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"b[itemprop='name']").text)+"\""
            Auction_Type="For Auction"
            Auctioneer="auctionsinternational"
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Img_URL,URL,Lot_No,Item_Name,Auction_Type,Auctioneer,imageName])
        try:
            driver.find_element(By.LINK_TEXT,"Next Page").click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Lot_No','Item_Name','Auction_Type','Auctioneer','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Lot_No','Item_Name','Auction_Type','Auctioneer','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'auctionsinternational_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['AuctionDate','Location','Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf            
            datadf.to_csv(os.path.join(processeddataFloderpath,'auctionsinternational_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]
    