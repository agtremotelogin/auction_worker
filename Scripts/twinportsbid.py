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
def twinportsbid(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):   
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    ##########################################################################
    def getdescription(url):
        driver.get(url)
        time.sleep(2)
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='Description-tab-1']").find_element(By.TAG_NAME,"div").text.strip())+"\""
            print(Description)
        except:
            try:
                Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[id='Description-tab-1']").find_elements(By.TAG_NAME,"p")[1].text.strip())+"\""
                print(Description)
            except:
                Description=""
        print(Description)        
        try:			
            Location=driver.find_element(By.XPATH,"//span[contains(text(), ' Site Location:')]").find_element(By.XPATH,"..").text.split("-")[1].strip()
            print(Location)
        except:            	
            try:
                Location=driver.find_element(By.CSS_SELECTOR,"p[class='m-0 text-center']").find_elements(By.TAG_NAME,"small")[1].text.strip()	
            except:	
                Location="N/A"	
        print(Location)					
        return pd.Series([Description,Location])
    
    
    driver.get("https://bid.twinportsbid.com/Public")
    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR,"input[id='txtSearch']").send_keys(keyword) 
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"span[class='input-group-addon searchText iconSearch']").click() 
    time.sleep(10)       
    try:        
        loops=int(driver.find_elements(By.XPATH,"//ul[@class='pagination public-pagination']/li[last()-1]/a")[1].text)
        print(loops)
    except:
        loops=0  
    
    data=[]
    for loop in range(loops):
        for item in driver.find_elements(By.CSS_SELECTOR,"div[class='bg-white border mt-2 px-1 py-3 d-flex  flex-wrap']"):
            try:        
                Lot_No=item.find_element(By.CSS_SELECTOR,"div[class='Auction-item-list']").find_element(By.TAG_NAME,"p").text.split(":")[1].strip()
            except:
                Lot_No=''             
            URL=uniqueLotNo(item.find_element(By.CSS_SELECTOR,"a[class='carousel-item watchlist-item-inner active']").get_attribute('href'))
            try:
                Img_URL=item.find_element(By.CSS_SELECTOR,"a[class='carousel-item watchlist-item-inner active']").find_element(By.TAG_NAME,'img').get_attribute('src')
            except:
                Img_URL=''            
            Item_Name="\""+removeSpecialChars(item.find_element(By.CSS_SELECTOR,"a[class='text-body']").text.strip())+"\""                  
            if(Item_Name=='""'):
                Item_Name=Item_Name+keyword
                print(Item_Name)
            auctiondateRow=item.find_element(By.CSS_SELECTOR,"span[class='mb-0 local-date-time']").text.strip()
            date_time_str = ' '.join(map(str,auctiondateRow.split(' ')[2:5]))
            try:
                AuctionDate =datetime.strptime(date_time_str, '%b %d %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate = datetime.strptime(date_time_str, '%B %d %Y').strftime('%m/%d/%Y')            
            print(AuctionDate)
            Auction_Type='For Auction'
            Auctioneer='twinportsbid'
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
            
    if loops==0:
        driver.close()       
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','AuctionDate','Auction_Type','Auctioneer','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','AuctionDate','Auction_Type','Auctioneer','imageName'])		
        datadf.to_csv(os.path.join(rawdataFloderpath,'twinportsbid_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No','Item_Name','Description','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf
            datadf.to_csv(os.path.join(processeddataFloderpath,'twinportsbid_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]  			