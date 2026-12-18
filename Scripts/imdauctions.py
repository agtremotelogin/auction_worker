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
import datetime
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
def imdauctions(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get("https://imdauctions.com/")
    time.sleep(10)
    try:
        driver.find_element(By.CSS_SELECTOR,"input[name='keywords']").send_keys(keyword)
    except:
        driver.find_element(By.XPATH,"//input[@name='keywords']").send_keys(keyword)
    driver.find_element(By.CSS_SELECTOR,"button[class='sabai-btn sabai-btn-sm sabai-directory-btn-search sabai-btn-block sabai-btn-primary']").click()
    time.sleep(10)    
    data=[]
    if driver.find_elements(By.CSS_SELECTOR,"div[id^='sabai-entity-content']"):
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[id^='sabai-entity-content']"):
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[itemprop='image']").get_attribute('src')
            except:
                time.sleep(5)
                Img_URL = prod.find_element(By.CSS_SELECTOR,"div[class='sabai-col-xs-3 sabai-directory-images']").find_element(By.TAG_NAME,"img").get_attribute('src')
                
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='sabai-directory-title']").text)+"\""
            print(Item_Name)
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='sabai-directory-title']").find_element(By.TAG_NAME,"a").get_attribute('href')
            try:
                Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='sabai-col-xs-12 featured_summary']").find_element(By.TAG_NAME,"p").text)+"\""
            except:
                Description=""            
            try:
                Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='sabai-directory-company']").text.split(':')[1].strip()
            except:
                Auctioneer=""            
            Auction_Type="For Auction"
                        
            Location=prod.find_element(By.CSS_SELECTOR,"div[class='sabai-directory-location']").text.split(':')[1].strip()
            try:            
                date_time_str=prod.find_element(By.CSS_SELECTOR,"div[class='sabai-directory-end_date']").text.split(':')[1].strip()
            except:
                date_time_str='00/00/0000'            
            try:
                AuctionDate = datetime.strptime(date_time_str, '%B %d, %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate = datetime.strptime(date_time_str, '%b %d, %Y').strftime('%m/%d/%Y')
            Lot_No=prod.get_attribute('id').split('-')[-1].strip()
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,imageName])
            
        datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']) 
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:        
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'imdauctions_'+keyword+'.csv'),index=False)
            driver.close()              
    else:
	    pass
	    driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]         