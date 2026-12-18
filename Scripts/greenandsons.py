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
def greenandsons(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()        
    driver.get("https://www.greenandsons.com/inventory/?%2Flistings%2Fsearch%3F=1&accountcrmid=66760&settingscrmid=66760&ftr=1&keywords=&submit=Submit")
    time.sleep(5) 		
    time.sleep(5) 		
    driver.find_element(By.CSS_SELECTOR,"input[id='list-search-autocomp-keywords']").send_keys(keyword)
    time.sleep(2)  			
    time.sleep(2)     
    driver.find_element(By.CSS_SELECTOR,"button[type='submit']").click()
    time.sleep(5)
    if driver.find_elements(By.XPATH,"//span[contains(text(), 'No Listings Found')]"):
        loopNoOfTime=0	
    else:  
        try:
            totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[class='listing-option-bar-content']").find_element(By.CSS_SELECTOR,"span[class='list-listings-count']").text.split('of ')[1].split(' ')[0].strip())
            loopNoOfTime=int(totalNoOfItemsOnSite/25)+1
            print(loopNoOfTime)
        except:
            loopNoOfTime=0  
        print(totalNoOfItemsOnSite)
    data=[]
    for lo in range(loopNoOfTime):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='ListingParentElement']"):
            actions.move_to_element(prod).perform()
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='listing-portion-title']").text)+"\""
            Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h3[class='listing-portion-title']").text)+"\""
            #print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='listing-image-blur']").find_element(By.CSS_SELECTOR,'img').get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"    
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"div[class='machine-location']").text
                print(Img_URL)
            except:
                Location="N/A" 	
            try:
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"span[class='add-update-time']").text
                print(Img_URL)
            except:
                AuctionDate="For Sale"		
            try:
                Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='listing-dealer-info']").find_element(By.CSS_SELECTOR,"span[class='spec-value']").text
                print(Img_URL)
            except:
                Auctioneer='greenandsons'	
            try:
                Lot_No=prod.find_element(By.CSS_SELECTOR,"a[class='list-listing-title-link']").get_attribute('href').split('for-sale/')[1].split('/')[0]
                print(Img_URL)
            except:
                try:
                    Lot_No=prod.find_element(By.CSS_SELECTOR,"a[class='list-listing-title-link']").get_attribute('href').split('online/')[1].split('?')[0]
                    print(Img_URL)
                except:			
                    Lot_No='N/A'
           					
            URL=prod.find_element(By.CSS_SELECTOR,"a[class='list-listing-title-link']").get_attribute('href')
            print(URL)
            Auction_Type = 'For Sale'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Auctioneer,Location,Auction_Type,Img_URL,AuctionDate,URL,imageName])
        try:
            if((lo+2)<loopNoOfTime):
                driver.find_element(By.LINK_TEXT,'Next').click()
                time.sleep(10)
        except:
            pass
            
    if loopNoOfTime==0 or len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auctioneer','Location','Auction_Type','Img_URL','AuctionDate','URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'greenandsons_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'greenandsons_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    

    
    
    