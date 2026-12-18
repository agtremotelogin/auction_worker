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
def dpaauctions(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(5)        
        try:
            Description ="\""+removeSpecialChars(driver.find_element(By.XPATH,"//div[@class='et_pb_text et_pb_module et_pb_bg_layout_light et_pb_text_align_left  et_pb_text_6']//div/text()[1]").text)+"\""
            print(Description)
        except:
            try:
                Description ="\""+removeSpecialChars(driver.find_element(By.XPATH,'//*[@id="post-26299"]/div/div[1]/div/div[2]/div[1]/div/div[2]/div[1]/text()[1]').text)+"\""
                print(Description)
            except:        
                Description=''             
        
        return pd.Series([Description])
    driver.get("https://www.dpaauctions.com/")
    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR,"input[name='keyword']").send_keys(keyword) 
    time.sleep(5)
    driver.find_element(By.CSS_SELECTOR,"input[id='searchsubmit']").click()
    time.sleep(5)
    loopNoOfTime=int(driver.find_element(By.XPATH,"//div[@class='search-nav-control']//div[2]//ul/a").text)
    print(loopNoOfTime)    
    data=[]
    for lo in range(loopNoOfTime):        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='panel search-item-container']"):
            Img_URL=prod.find_element(By.CSS_SELECTOR,"img[alt='auction-item']").get_attribute('src')
            print(Img_URL)
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='search-item-details']").find_element(By.TAG_NAME,"a").get_attribute('href')
            print(URL)                
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='search-item-title']").text)+"\""
            print(Item_Name)            
            Auction_Type="For Auction"
            Auctioneer='dpaauctions'            
            Location = prod.find_element(By.CSS_SELECTOR,"div[class='search-item-subsection search-item-location']").text.split('Location:')[1].strip()
            print(Location)
            Lot_No=prod.find_element(By.CSS_SELECTOR,"h5[class='search-item-id']").text.split()[1].strip()
            print(Lot_No)
            AuctionDate = prod.find_element(By.XPATH,"//div[@class='search-item-subsection search-item-time']/p[2]").text.split('|')[0].strip()
            print(AuctionDate)
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Img_URL,URL,Item_Name,Auction_Type,Location,Lot_No,AuctionDate,Auctioneer,imageName])
        try:
            driver.find_element(By.XPATH,"//div[@class='search-nav-control']//div[2]//li[last()]/a").click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Location','Lot_No','AuctionDate','Auctioneer','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Location','Lot_No','AuctionDate','Auctioneer','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'dpaauctions_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf	       
            datadf.to_csv(os.path.join(processeddataFloderpath,'dpaauctions_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    