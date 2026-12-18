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
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def mdavisgroup(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()  
    driver.get('https://bid.mdavisgroup.com/lots?term=')
    time.sleep(10)    
    noOfItems =''
    #try:
        #driver.find_element_by_css_selector("a[id='lot-list-view-list']").click()	
        #time.sleep(5)
    #except:
        #noOfItems = driver.find_element_by_css_selector("div[class='ui message']").text.strip()
    data=[]
    loop=True
    while loop:
        if (noOfItems != ''):
            pass
        else:
            for prod in driver.find_elements(By.CSS_SELECTOR, "div[id^='lot-list-item']"):
                #print(prod.text)
                try:
                    Img_URL=prod.find_element(By.CSS_SELECTOR, "img[name='lot-image']").get_attribute('src')
                except:
                    Img_URL="No Photos Available"
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "a[name='lot-title']").text)+"\""                
                try:
                    Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "div[class='description lot-description']").find_element(By.TAG_NAME, 'p').text)+"\""
                except:
                    Description='N/A'
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[name='lot-title']").get_attribute('href'))
                Lot_No=URL.split('lot-details/')[1]
                Location=prod.find_element(By.CSS_SELECTOR, "span[class='meta content']").find_element(By.TAG_NAME, 'strong').text
                try:
                    AuctionDate=prod.find_element(By.CSS_SELECTOR, "div[class='item auction-date']").find_element(By.TAG_NAME, 'div').find_element(By.TAG_NAME, 'span').text.split(':')[1].strip()
                except:
                    AuctionDate='00/00/0000'                
                					
                Auction_Type="For Auction"                
                Auctioneer='mdavisgroup'
                if URL !='Available': 
                    data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
                else:
                    pass                
               
            try:
                driver.find_element(By.XPATH,"//div[@class='ui mini pagination menu mobile hidden']//a[last()][1]").click()
                time.sleep(5)
            except:
                loop=False            
    if len(data)==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])        
        if len(datadf)==0:
            driver.close()
        else:    
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 