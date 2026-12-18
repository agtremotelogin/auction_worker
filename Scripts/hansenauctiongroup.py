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
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def hansenauctiongroup(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)			
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"a[id='bw_location']").text            
        except:
            Location='N/A'        
        AuctionDate=""
        try:
            AuctionDateText=driver.find_element(By.CSS_SELECTOR,"ul[class='list-unstyled blog-info']").find_element(By.TAG_NAME,'strong').text.split('at')[0]
            date_time_str =  ' '.join(map(str,AuctionDateText)).strip()
            print(date_time_str)
            try:
                AuctionDate =datetime.strptime(date_time_str.strip(), '%B %d %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate =datetime.strptime(date_time_str.strip(), '%b %d %Y').strftime('%m/%d/%Y')
        except:
            AuctionDate='00/00/0000'              
        print(AuctionDate)
        return pd.Series([Location,AuctionDate])	
    driver.get('https://www.hansenauctiongroup.com/auctions/search')
    time.sleep(10)   
    driver.find_element(By.CSS_SELECTOR,"input[name='keywords']").send_keys(keyword) 
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"button[class='btn-u btn-block btn-default']").click()
    time.sleep(5)
    try:        
        totalnoofitemsonsite=int(driver.find_element(By.CSS_SELECTOR,"div[class='alert alert-info rounded']").text.split('results')[0])
        loops=int(totalnoofitemsonsite/25)+1
    except:
        loops = 0
               
    data=[]
    for lo in range(loops):        
        time.sleep(2)        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='row margin-bottom-40']"):           
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME,'a').text)+"\""
            print(Item_Name)
            try:
                Description="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='margin-bottom-10']").text	)+"\""
                print(Description)
            except:
                Description=''            
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='lazyOwl img-responsive ls-is-cached lazyloaded']").get_attribute('src')
                print(Img_URL)			
            except:
                Img_URL=''
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='col-md-7 col-sm-6 col-xs-12']").find_element(By.TAG_NAME,'a').get_attribute('href')
            #print(URL)
            Lot_No=URL.split('=')[1]
            print(Lot_No)
            Auctioneer='hansenauctiongroup'
            Auction_Type='For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,Auction_Type,Auctioneer,Img_URL,URL,imageName])
                   
        try:
            driver.find_elements(By.XPATH,"//a[contains(text(), '>')]")[0].click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auction_Type','Auctioneer','Img_URL','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','Auction_Type','Auctioneer','Img_URL','URL','imageName'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'hansenauctiongroup_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'hansenauctiongroup_'+keyword+'.csv'),index=False)
            driver.close() 
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 