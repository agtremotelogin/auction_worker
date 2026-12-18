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
def auctionbyobrien(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    
    ##########################################################################
    def getdescription(url):
        driver.get(url)
        time.sleep(2)
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='panel-body description']").text)+"\""
        except: 
            Description="N/A"
        date_time_str=''
        AuctionDate=''        
        try:
            date_time_str=driver.find_element(By.CSS_SELECTOR,"h1[class='event-title']").find_element(By.TAG_NAME,"a").text.split("-")[0].strip()
        except: 
            try:
                auctiondateRow=driver.find_element(By.CSS_SELECTOR,"span[class='awe-rt-endingDTTM']").text
                date_time_str = ' '.join(map(str,auctiondateRow.split(' ')[1:4]))
            except:			
                AuctionDate="00/00/0000" 
        try:
            AuctionDate =datetime.strptime(date_time_str, '%B %d, %Y').strftime('%m/%d/%Y')
        except:
            try:
                AuctionDate = datetime.strptime(date_time_str, '%b %d, %Y').strftime('%m/%d/%Y')
            except:     
                AuctionDate="00/00/0000"   
        print(AuctionDate) 
               
        driver.find_element(By.CSS_SELECTOR,"div[class='col-sm-7 col-md-9 clearfix']").find_element(By.TAG_NAME,"p").find_element(By.TAG_NAME,"a").click()
        time.sleep(3)        
        Location=''            
        return pd.Series([Description,AuctionDate,Location])
    
    ##########################################################################
    driver.get("https://online.auctionsbyobrien.com/")
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"li[class='nav-item hidden-sm']").click()	
    time.sleep(5)	
    driver.find_element(By.CSS_SELECTOR,"input[name='FullTextQuery']").send_keys(keyword)
    time.sleep(2)	
    driver.find_element(By.CSS_SELECTOR,"span[class='input-group-btn']").find_element(By.TAG_NAME,"button").click()
    time.sleep(5)
    loopNoOfTime=''
    if driver.find_elements(By.XPATH,"//p[contains(text(), 'Sorry, there were no results for your search.')]"):
        totalNoOfItemsInPage=0
        loopNoOfTime=False
    else:        
        loopNoOfTime=True    
    data=[]    
    count=0
    while loopNoOfTime:
        for item in driver.find_elements(By.CSS_SELECTOR,"div[class='gallery-col-xxs col-xs-6 col-lg-4 galleryUnit']"):
            Lot_No=item.find_element(By.CSS_SELECTOR,"h1[class='galleryTitle gallery_shortTitle']").find_element(By.TAG_NAME,"a").find_elements(By.TAG_NAME,"span")[0].text.split()[1].strip()
            print(Lot_No)
            URL=item.find_element(By.CSS_SELECTOR,"h1[class='galleryTitle gallery_shortTitle']").find_element(By.TAG_NAME,'a').get_attribute('href')
            print(URL)			
            Img_URL=item.find_element(By.CSS_SELECTOR,"img[class='img-responsive']").get_attribute('src')
            Item_Name="\""+removeSpecialChars(item.find_element(By.CSS_SELECTOR,"h1[class='galleryTitle gallery_shortTitle']").find_element(By.TAG_NAME,'a').text)+"\""
            Auction_Type = 'For Auction'
            Auctioneer = 'auctionbyobrien'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,URL,Img_URL,Item_Name,Auction_Type,Auctioneer,imageName])
            
        """try:
            driver.find_element_by_link_text("Next page").click()
            time.sleep(3)
        except:
            pass"""
        loopNoOfTime=False            
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Auction_Type','Auctioneer','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Auction_Type','Auctioneer','imageName'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'auctionbyobrien_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf
            datadf.to_csv(os.path.join(processeddataFloderpath,'auctionbyobrien_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 