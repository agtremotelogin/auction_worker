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
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def gsaauctions(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    
    ##########################################################################
    def getdescription(URL):
        driver.get(URL)
        time.sleep(5)
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"p[class='usa-auction-description-text']").text)+"\""
            print(Description)
        except:
            Description = 'N/A'
        try:    
            Img_URL=driver.find_element(By.CSS_SELECTOR,"div[class='imageSliderPadding']").find_elements(By.TAG_NAME,'img').get_attribute('src')
            print(Img_URL)
        except:
            try:
                Img_URL=driver.find_element(By.CSS_SELECTOR,"div[class='imageSliderPadding']").find_element(By.TAG_NAME,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL=''
        try:
            AuctionDate=driver.find_element(By.XPATH,"//div[@class='grid-row grid-gap-4 auctionViewActions']//div[@class='desktop:grid-col-3']").text.split('Closing Time:')[1].split()[0].strip()
            print(AuctionDate)
        except:
            AuctionDate=''
        Lot_No=URL[-6:]
        try:
            imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
        except:
            imageName='Not available'        
        return pd.Series([Description,AuctionDate,Img_URL,Lot_No,imageName])
    
    ##########################################################################
    driver.get("https://gsaauctions.gov/auctions/home")
    time.sleep(10)
    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR,'input[id="advanced-auction-search-id"]').send_keys(keyword)
    time.sleep(3)    
    driver.find_element(By.CSS_SELECTOR,'button[id="auction-main-search"]').click()
    time.sleep(10)
    try:
        driver.find_element(By.CSS_SELECTOR,"button[class='out-button usa-button   ']").click()
    except:
        pass    
    try:    
        totalNoOfItemsInPage=int(driver.find_element(By.CSS_SELECTOR,"h2[class='item-search-result-header h-red']").text.split('-')[1].split()[0].strip())
        print(totalNoOfItemsInPage)         
        loops=int(totalNoOfItemsInPage/50)+1
    except:
        loops=0    
            
    data=[]
    print(loops)    
    for loop in range(loops):
        for item in driver.find_elements(By.CSS_SELECTOR,"div[class=' usa-card__container']"):
                   
            URL=item.find_element(By.CSS_SELECTOR,"div[class='grid-row']").find_element(By.TAG_NAME,'a').get_attribute('href')
            print(URL)
            
            try:                
                Item_Name="\""+removeSpecialChars(item.find_element(By.CSS_SELECTOR,"li[class='auction-name']").text)+"\""
                print(Item_Name)
            except:
                Item_Name=''
            try:                
                Location=item.find_element(By.CSS_SELECTOR,"li[class='auction-location']").text.split('Location')[1].strip()
                print(Location)
            except:
                Location=''            
            Auction_Type ='For Auction'
            Auctioneer ='gsaauctions'
            data.append([URL,Item_Name,Location,Auction_Type,Auctioneer])            
        try:
            driver.find_element(By.CSS_SELECTOR,"button[id='next-page-button-bottom']").click()
            time.sleep(3)
        except:
            pass
            
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['URL','Item_Name','Location','Auction_Type','Auctioneer'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['URL','Item_Name','Location','Auction_Type','Auctioneer'])          
        datadf.to_csv(os.path.join(rawdataFloderpath,'gsaauctions_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Lot_No','imageName','Description','AuctionDate','Img_URL']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf            
            datadf.to_csv(os.path.join(processeddataFloderpath,'gsaauctions_'+keyword+'.csv'),index=False)
            driver.close() 
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 