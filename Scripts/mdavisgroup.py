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
def mdavisgroup(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()  
    driver.get('https://bid.mdavisgroup.com/lots?term=')
    time.sleep(10)    
    noOfItems =''
    driver.find_element(By.CSS_SELECTOR,"input[id='header-search']").send_keys(keyword)
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"button[class='ui primary button mobile hidden']").click()
    data=[]
    loops=''
    if len(driver.find_elements(By.CSS_SELECTOR, "div[id^='lot-list-item']")):
        loops=True
    else:
        loops=False    
    while loops:
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[id^='lot-list-item']"):                
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR, "img[name='lot-image']").get_attribute('src')
            except:
                Img_URL="No Photos Available"
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "a[name='lot-title']").text)+"\""
            
            Description='N/A'
            URL=prod.find_element(By.CSS_SELECTOR, "a[name='lot-title']").get_attribute('href')
            Lot_No=URL.split('lot-details/')[1]
            print(Lot_No)
            Location=prod.find_element(By.CSS_SELECTOR, "span[class='meta content']").find_element(By.TAG_NAME, 'strong').text
            AuctionDateText=prod.find_element(By.CSS_SELECTOR, "div[class='item auction-date']").find_element(By.TAG_NAME, 'div').find_element(By.TAG_NAME, 'span').text.strip()
            dt=datetime.today()
            Month=AuctionDateText.strip().split()[0]
            auctiondateRow = AuctionDateText+' ' +str(dt.year)
            print(auctiondateRow)
            try:
                AuctionDate = datetime.strptime(auctiondateRow, '%B %d %Y').strftime('%m/%d/%Y')
            except:
                try:
                    AuctionDate = datetime.strptime(auctiondateRow, '%b %d %Y').strftime('%m/%d/%Y')
                    print ("The date is", AuctionDate)
                except:
                    AuctionDate=''                
            Auction_Type="For Auction"
            #print(Auction_Type)
            Auctioneer='mdavisgroup'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,imageName])
                  
        try:
            driver.find_element(By.XPATH,"//div[@class='ui mini pagination menu mobile hidden']//a[last()][1]").click()
            time.sleep(5)
        except:
            loops=False            
    if len(data)==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])        
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:              
            datadf.to_csv(os.path.join(processeddataFloderpath,'mdavisgroup_'+keyword+'.csv'),index=False)
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf  
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 