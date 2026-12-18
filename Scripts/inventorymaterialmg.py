import os
import time
#os.chdir(r'C:\\Users\\admin')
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
import sys
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def inventorymaterialmg(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()         
    def getdescription(URL):
        driver.get(URL)
        #WebDriverWait(driver, 30).until(expected_conditions.presence_of_element_located((By.ID, "lot-detail-content-container")))
        time.sleep(2)
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.ID,"description").text)+"\""
        except:
            Description=''
        AuctionDateRaw=	""		
        try:
            driver.find_element(By.LINK_TEXT,"Dates & Times").click()
            time.sleep(1)
            AuctionDateRaw=driver.find_element(By.XPATH, "//label[contains(text(), 'Bidding Ends:')]").find_element(By.XPATH, "..").find_element(By.XPATH, "..").text.split('at')[0].strip().split(',')[1:]
        except:
            try:
                AuctionDateRaw=driver.find_element(By.XPATH, "//label[contains(text(), 'Bidding Starts:')]").find_element(By.XPATH, "..").find_element(By.XPATH, "..").text.split('at')[0].strip().split(',')[1:] 
            except:	
                AuctionDate=""
        date_time_str =  ' '.join(map(str,AuctionDateRaw)).strip()
        print(date_time_str)
        try:
            AuctionDate = datetime.strptime(date_time_str, '%B %d %Y').strftime('%m/%d/%Y')
        except:
            AuctionDate = datetime.strptime(date_time_str, '%b %d %Y').strftime('%m/%d/%Y')
        print ("The date is", AuctionDate)				
        try:
            driver.find_element(By.LINK_TEXT,"Locations").click()
            time.sleep(1)
            Location=driver.find_element(By.ID,"locations").text
        except:
            Location=""      
        return pd.Series([Description,AuctionDate,Location])    
    driver.get("https://inventory.materialmg.com/items/page/1")
    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR,"input[id='search-string']").send_keys(keyword) 
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"input[name='itemsearch']").click() 
    time.sleep(10)    
    loops=int(driver.find_elements(By.CSS_SELECTOR,"div[class='l']")[0].text.split('of')[1].strip())
    print(loops)
          
    data=[]
    for loop in range(loops):        
        for prod in driver.find_element(By.CSS_SELECTOR,"table[class='gallery npc grid']").find_elements(By.CSS_SELECTOR,"tr[itemtype='http://schema.org/Offer']"):
            Lot_No=(prod.find_elements(By.TAG_NAME,'td')[0].text)
            Img_URL=(prod.find_elements(By.TAG_NAME,'td')[1].find_element(By.TAG_NAME,'img').get_attribute('src'))
            URL=(prod.find_elements(By.TAG_NAME,'td')[1].find_element(By.TAG_NAME,'a').get_attribute('href'))
            Item_Name="\""+removeSpecialChars(prod.find_elements(By.TAG_NAME,'td')[2].find_element(By.TAG_NAME,'a').text)+"\""
            Auction_Type='For Auction'
            Auctioneer='MMRD'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Img_URL,URL,Item_Name,Auction_Type,Auctioneer,imageName])        
        try:
            driver.find_element(By.LINK_TEXT,"Next Page").click()
        except:
            pass    
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Img_URL','URL','Item_Name','Auction_Type','Auctioneer','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Img_URL','URL','Item_Name','Auction_Type','Auctioneer','imageName'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'inventorymmrd_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf	             
            datadf.to_csv(os.path.join(processeddataFloderpath,'inventorymmrd_'+keyword+'.csv'),index=False)
            driver.close()  
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]  
    