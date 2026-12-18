import os
import time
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
from filterScripts import filterdataframe,removeSpecialChars
def kbid(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Description=driver.find_element(By.CSS_SELECTOR,"div[class='lot-detail-description description-wrap-fix']").text
        except:
            Description='N/A'  
        try:
            auctiondateRaw=driver.find_element(By.CSS_SELECTOR,"span[id='lot_scheduled_close']").text.strip()
            date_time_str =  ' '.join(map(str,auctiondateRaw.split(' ')[1:4])).strip()
            print("date_time_str",date_time_str)            
            try:			
                AuctionDate =datetime.strptime(date_time_str, '%B %d, %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate =datetime.strptime(date_time_str, '%b %d, %Y').strftime('%m/%d/%Y')			
            print("AuctionDate",AuctionDate)
        except:
            AuctionDate='N/A'              
        return pd.Series([Description,AuctionDate])    
    driver.get("https://www.k-bid.com/auction/search?lot_list_format=short&page=1&auction_id=&search_phrase_inline=&category_ids=106%2C76%2C128%2C94%2C127%2C93%2C15%2C87%2C24%2C100%2C82%2C88%2C108%2C86%2C117%2C111%2C126%2C14%2C22%2C17%2C18%2C83%2C92%2C23%2C21%2C13%2C96%2C119%2C98%2C110%2C95%2C16%2C32%2C89%2C30%2C31%2C29%2C26%2C25%2C114%2C27%2C101%2C124%2C28&affiliate_id=0&distance_radius=-1&distance_zip=&min_bid_amount=&max_bid_amount=&lot_sort_field=close&search=Search")
    time.sleep(5)
    try:
        loopNoOfTime=int(driver.find_elements(By.XPATH,"//ul[@id='pagination']/li[last()-1]/a")[0].text)        
    except:        
        loopNoOfTime=0    
    Item_Name=[]
    URL=[]
    Img_URL=[]    
    Location=[]
    Auctioneer=[]
    Lot_No=[]    
    for lo in range(loopNoOfTime):        
        time.sleep(5)
        for ti in driver.find_elements(By.CSS_SELECTOR,"h4[id^='itemTitle']"):
            Item_Name.append("\""+removeSpecialChars(ti.text)+"\"")
            URL.append(ti.find_element(By.TAG_NAME,"a").get_attribute('href'))
        for im in driver.find_elements(By.CSS_SELECTOR,"div[class='col-xs-12 col-sm-4']"):
            try:
                Img_URL.append(im.find_element(By.TAG_NAME,'img').get_attribute('src'))
            except:
                Img_URL.append("No Image Available")              
        for loc in driver.find_elements(By.CSS_SELECTOR,"div[class='col-lg-12']"):
            Location.append(loc.find_elements(By.CSS_SELECTOR,'small')[-2].text)            
        for auc in driver.find_elements(By.CSS_SELECTOR,"div[class='col-lg-12']"):
            Auctioneer.append(auc.find_elements(By.CSS_SELECTOR,'small')[0].text.split('by')[1])            
        for lot in driver.find_elements(By.CSS_SELECTOR,"div[class='col-xs-2']"):
            Lot_No.append(lot.text.split(":")[1].strip())       			
        Auction_Type = 'For Auction'
        try:
            driver.find_elements(By.XPATH,"//ul[@id='pagination']/li[last()]/a")[0].click()
        except:
            pass
    if loopNoOfTime==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame({'Lot_No':Lot_No,'Item_Name':Item_Name,'Location':Location,'Auction_Type':Auction_Type,'Auctioneer':Auctioneer,'URL':URL,'Img_URL':Img_URL})
        lengthOfDataFrame=pd.DataFrame({'Lot_No':Lot_No,'Item_Name':Item_Name,'Location':Location,'Auction_Type':Auction_Type,'Auctioneer':Auctioneer,'URL':URL,'Img_URL':Img_URL})        
        if len(datadf)==0:
            driver.close()
        else:
            datadf['Description','AuctionDate'] = datadf.apply(lambda row:GetDetailsOfItem(row['URL']) , axis = 1)        
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]  
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
        