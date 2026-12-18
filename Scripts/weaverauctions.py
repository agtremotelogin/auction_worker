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
def weaverauctions(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()	
    driver.get('https://weaverauctions.com/allseach_item.php?querystr=')
    time.sleep(10)
    time.sleep(10)
    time.sleep(10) 
    try:
        driver.find_element(By.CSS_SELECTOR,"button[class='close']").click()
    except:
        pass    
    driver.find_element(By.CSS_SELECTOR,"input[class='submit_on_enter1']").send_keys(keyword) 
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"input[id='querystrBtn1']").click() 
    time.sleep(10)       
    data=[]
    loop=True
    while loop:
        if driver.find_element(By.CSS_SELECTOR,"h4[class='h5 g-color-dark-blue g-font-weight-600 g-mb-10']").text == "We've searched all our items and did not find any results.":
            pass
        else:
            for prod in driver.find_elements(By.CSS_SELECTOR,"div[id='AuctList']"):
                #print(prod.text)
                try:
                    Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='img-fluid img-thumbnail']").get_attribute('src')
                except:
                    Img_URL="No Photos Available"
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h4[class='h5 g-color-dark-blue g-font-weight-600 g-mb-10']").text)+"\""
                try:
                    Lot_No=prod.find_element(By.CSS_SELECTOR,"div[class='lotNum']").text
                except:
                    try:
                        Lot_No=prod.find_element(By.CSS_SELECTOR,"a[class='btn u-btn-primary g-font-weight-600 g-font-size-15 text-uppercase']").get_attribute('href').split('detail-')[1].split('.')[0]
                    except:  
                        Lot_No="N/A"					
                try:
                    Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='g-mb-10 metaData']").find_element(By.TAG_NAME,'em').text)+"\""
                except:
                    Description='N/A'
                URL=prod.find_element(By.CSS_SELECTOR,"a[class='btn u-btn-primary g-font-weight-600 g-font-size-15 text-uppercase']").get_attribute('href')
                try:                
                    Location=prod.find_elements(By.CSS_SELECTOR,"div[class='g-mb-10 metaData itemLocation']")[0].find_element(By.TAG_NAME,'span').text
                except:
                    Location='N/A'  
                print(Location)
                try:                
                    date_time_obj=prod.find_elements(By.CSS_SELECTOR,"div[class='g-mb-10 metaData itemLocation']")[1].find_element(By.TAG_NAME,"em").text.split(':')[1].split('-')[1].strip()
                except:
                    try:
                        date_time_obj=prod.find_elements(By.CSS_SELECTOR,"div[class='g-mb-10 metaData itemLocation']")[1].find_element(By.TAG_NAME,"em").text.split(':')[1].strip()   
                    except:                
                        date_time_obj=""
                #print(date_time_obj)                        
                try:
                    AuctionDate = datetime.strptime(date_time_obj, '%B %d/%y').strftime('%m/%d/%Y')
                except:
                    AuctionDate = datetime.strptime(date_time_obj, '%b %d/%y').strftime('%m/%d/%Y')
                #print ("The date is", AuctionDate)
                Auction_Type='For Auction'
                Auctioneer='weaverauctions'
                try:
                    imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
                except:
                    imageName='Not available'           
                data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,imageName])
                
        loop=False
            
    if len(data)==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:        
           FinalInsertedCount=datadf 
           FinalInsertedCountDF=datadf          
           datadf.to_csv(os.path.join(processeddataFloderpath,'weaverauctions_'+keyword+'.csv'),index=False)
           driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 