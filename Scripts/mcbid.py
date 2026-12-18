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
def mcbid(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    
    ##########################################################################
    def getdescription(url):
        driver.get(url)
        time.sleep(2)
        Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"td[class='description']").text)+"\""
        Location=driver.find_element(By.CSS_SELECTOR,"p[class='mt-4']").text		
        driver.find_element(By.CSS_SELECTOR,"td[class='titledatetime']").find_element(By.TAG_NAME,'a').click()
        time.sleep(2)
        AuctionDate=driver.find_element(By.CSS_SELECTOR,"td[class='adatetime']").text
        return pd.Series([Description,AuctionDate,Location])
    
    ##########################################################################
    driver.get("https://www.mc-bid.com/auctions")
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[class='searchInput']").send_keys(keyword)
    driver.find_element(By.CSS_SELECTOR,"button[type='submit']").click()
    time.sleep(5)
    if driver.find_elements(By.XPATH,"//p[contains(text(), 'No Auctions Found')]"):
        totalNoOfItemsInPage=0
        loops=0
    else:
        totalNoOfItemsInPage=int(driver.find_element(By.CSS_SELECTOR,"td[class='searchinfo']").text.split('(')[1].split()[0])
        itemsperpage=50
        print(totalNoOfItemsInPage)
        loops=int(totalNoOfItemsInPage/itemsperpage)+1
            
    data=[]
    print(loops)
    for loop in range(loops):
        for item in driver.find_element(By.ID,"DataTable").find_element(By.TAG_NAME,'tbody').find_elements(By.CSS_SELECTOR,"tr[valign='top']"):
            Lot_No=item.find_elements(By.TAG_NAME,'td')[0].find_element(By.TAG_NAME,'a').text
            URL=item.find_elements(By.TAG_NAME,'td')[0].find_element(By.TAG_NAME,'a').get_attribute('href')
            Img_URL=item.find_elements(By.TAG_NAME,'td')[1].find_element(By.TAG_NAME,'img').get_attribute('src')
            Item_Name="\""+removeSpecialChars(item.find_elements(By.TAG_NAME,'td')[2].text)+"\""
            Auction_Type = 'For Auction'
            Auctioneer = 'mc-bid'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,URL,Img_URL,Item_Name,Auction_Type,Auctioneer,imageName])
            
        try:
            driver.find_element(By.LINK_TEXT,"Next page").click()
            time.sleep(3)
        except:
            pass
            
    if loops==0 or len(data)==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Auction_Type','Auctioneer','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Auction_Type','Auctioneer','imageName'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'mc-bid_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf		
            datadf.to_csv(os.path.join(processeddataFloderpath,'mc-bid_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]