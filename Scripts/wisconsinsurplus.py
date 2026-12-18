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
def wisconsinsurplus(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF): 
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    ##########################################################################
    def getdescription(url):
        driver.get(url)
        time.sleep(2)       
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='Description-tab-1']").find_elements(By.TAG_NAME,"li")[1].text.strip())+"\""
            print(description)
        except:
            try:
                Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='Description-tab-1']").find_element(By.TAG_NAME,"font").text.strip())+"\""
                print(description)
            except:
                Description="N/A"
        try:			
            Location=driver.find_element(By.XPATH,"//span[contains(text(), ' Site Location:')]").find_element(By.XPATH,"..").text.split("-")[1].strip()
            #print(Location)
        except:            	
            try:
                Location=driver.find_element(By.XPATH,"//span[contains(text(), ' Site Location:')]").find_element(By.XPATH,"..").text.strip()
                #print(Location)				
            except:
                try:
                    Location=driver.find_element(By.CSS_SELECTOR,"a[title='Click here for Map']").text.strip()	
                except:	
                    Location="N/A"	
        print(Location)					
        return pd.Series([Description,Location])    
    
    driver.get("https://bid.wisconsinsurplus.com/Public/")
    time.sleep(10) 
    driver.find_element(By.CSS_SELECTOR,"input[id='txtSearch']").send_keys(keyword) 
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"span[class='input-group-addon searchText iconSearch']").click() 
    time.sleep(10)       
    if driver.find_elements(By.XPATH,"//span[contains(text(), '  No Data Available')]"):
        totalNoOfItemsInPage=0
        loops=0
    else:
        totalNoOfItemsInPage=int(driver.find_element(By.CSS_SELECTOR,"div[class='mb-3 mr-2 font-weight-600 show-enteries']").text.split('of')[1].split()[0].strip())        
        loops=int(totalNoOfItemsInPage/100)+1            
    print(loops)
    data=[]
    for loop in range(2):
        for item in driver.find_elements(By.CSS_SELECTOR,"div[class='bg-white border mt-2 px-1 py-3 d-flex  flex-wrap']"):            
            Lot_No=item.find_element(By.CSS_SELECTOR,"span[class='linkbuttons']").text.split("-")[1].strip()
            URL=item.find_element(By.CSS_SELECTOR,"a[class='carousel-item watchlist-item-inner active']").get_attribute('href')
            Img_URL=item.find_element(By.CSS_SELECTOR,"a[class='carousel-item watchlist-item-inner active']").find_element(By.TAG_NAME,'img').get_attribute('src')
            Item_Name="\""+removeSpecialChars(item.find_element(By.CSS_SELECTOR,"a[class='text-body']").text.strip())+"\""
            auctiondateRow=item.find_elements(By.CSS_SELECTOR,"span[class='mb-0 local-date-time']")[1].text.strip()
            date_time_str = ' '.join(map(str,auctiondateRow.split(' ')[2:5]))
            try:
                AuctionDate =datetime.strptime(date_time_str, '%b %d %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate = datetime.strptime(date_time_str, '%B %d %Y').strftime('%m/%d/%Y')            
            print(AuctionDate)
            Auction_Type='For Auction'
            Auctioneer='wisconsinsurplus'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,URL,Img_URL,Item_Name,AuctionDate,Auction_Type,Auctioneer,imageName])            
        try:
            if(loop<=(loops-2) and not(loops<0)):
                driver.find_element(By.LINK_TEXT,"Next").click()
                time.sleep(3)
        except:
            pass
            
    if loops==0 or len(data)==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','AuctionDate','Auction_Type','Auctioneer','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','AuctionDate','Auction_Type','Auctioneer','imageName'])		
        datadf.to_csv(os.path.join(rawdataFloderpath,'wisconsinsurplus_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No','Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf 
            datadf.to_csv(os.path.join(processeddataFloderpath,'wisconsinsurplus_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 		