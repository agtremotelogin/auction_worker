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
def Bigiron(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        WebDriverWait(driver, 30).until(expected_conditions.presence_of_element_located((By.ID, "form-content")))
        return "\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='overview-section']").text)+"\""
    driver.get("https://www.bigiron.com/")
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[class='form-control header-search-box search-term wants-enter']").send_keys(keyword)
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"a[class='btn btn-muted']").click()
    time.sleep(5)
    loopNoOfTime=''    
    try:
        loopNoOfTime=int(driver.find_elements(By.XPATH,"//div[@class='pager-pagination']/span[last()-1]/a")[0].text)
        print(loopNoOfTime)        
    except:
        loopNoOfTime=0
    data=[]
    for lo in range(loopNoOfTime):
        for prod in driver.find_element(By.CSS_SELECTOR,"ul[class='pager-list']").find_elements(By.CSS_SELECTOR,"li[class='pager-list-item']"):
            try:
                Img_URL=prod.find_element(By.TAG_NAME,'img').get_attribute('src')
            except:
                Img_URL=''            
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='lot-title']").text)+"\""
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='lot-title']").find_element(By.TAG_NAME,"a").get_attribute('href')
            Lot_No=prod.find_element(By.CSS_SELECTOR,"span[class='lot-tracking-number']").text
            Location=prod.find_element(By.CSS_SELECTOR,"span[class='lot-locale']").text
            AuctionDate =''
            try:
                date_time_str=prod.find_element(By.CSS_SELECTOR,"span[class='lot-auction']").text			
                #date_time_str = 'April 20, 2022'
                try:
                    AuctionDate = datetime.strptime(date_time_str, '%B %d, %Y').strftime('%m/%d/%Y')
                except:
                    AuctionDate = datetime.strptime(date_time_str, '%b %d, %Y').strftime('%m/%d/%Y')
            except: 
                AuctionDate ="00/00/0000"            
            Auctioneer='bigiron'
            Auction_Type ='For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No, Item_Name, Location, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL,imageName])
                            
        try:
            driver.find_element(By.XPATH,"//div[@class='pager-pagination']/span[last()]/a").click()
            time.sleep(10)
        except:
            pass        
        
        time.sleep(5)        
    if loopNoOfTime==0:
        driver.close()
    else:    
        datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No', 'Item_Name', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])        
        # datadf.to_csv(os.path.join(rawdataFloderpath,'bigiron_'+keyword+'.csv'),index=False)
        # datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf['Description'] = datadf.apply(lambda row:GetDetailsOfItem(row['URL']) , axis = 1)
            datadf = datadf[['Lot_No', 'Item_Name', 'Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf           
            # datadf.to_csv(os.path.join(processeddataFloderpath,'bigiron_'+keyword+'.csv'),index=False)
            driver.close() 
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]