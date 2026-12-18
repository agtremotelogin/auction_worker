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
def bismanonline(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        
        Auction_Type='For Sale'
        
        try:
            AuctionDate=driver.find_element(By.ID,"BMOAvSection1-AdOptionValueExpiresDrop").text
        except:
            AuctionDate='N/A'
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='BMOAVSection1-descriptionBox-a']").text)+"\""
        except:
            Description='N/A'            
        return pd.Series([Auction_Type,AuctionDate,Description])
    driver.get("https://touch.bismanonline.com/")
    time.sleep(10)
    time.sleep(10)
    try:
        WebDriverWait(driver, 55).until(expected_conditions.presence_of_element_located((By.ID, "mobTipsBox")))   
    except:
        pass    
    driver.find_element(By.XPATH,"""//*[@id="mobTipsBox"]/a""").click()
    time.sleep(20)
    driver.find_element(By.ID,"bmoMobile_searchInput").send_keys(keyword)
    driver.find_element(By.ID,'bmoMobile_navBarSearchBtn').click()
    time.sleep(30)
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"span[class='bmoSearchResultsHeader_ResultCount']").text)
    try:
        loopNoOfTime=int(totalNoOfItemsOnSite/30)+1 
    except:
        loopNoOfTime=0    
    data=[]
    for lo in range(loopNoOfTime):
        actions = ActionChains(driver)
        time.sleep(5)        
        for prod in driver.find_elements(By.XPATH,"//div[@class='ui card bmoAdListRow_bigSinglePhoto ']"):
            actions.move_to_element(prod).perform()
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='noPrintableHide']").get_attribute('bmo-x-adimage')
            except:
                Img_URL='N/A'            
            try:
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='bmoAdListRow_title_bigSinglePhoto']").find_element(By.TAG_NAME,'a').text)+"\""
            except:
                try:
                    Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='bmoAdListRow_title_bigSinglePhoto adListRowTitleBold']").find_element(By.TAG_NAME,'a').text)+"\""
                except:
                    Item_Name='N/A'
            try:
                URL=prod.find_element(By.CSS_SELECTOR,"div[class='bmoAdListRow_title_bigSinglePhoto']").find_element(By.TAG_NAME,'a').get_attribute("href")
            except:
                try:
                    URL=prod.find_element(By.CSS_SELECTOR,"div[class='bmoAdListRow_title_bigSinglePhoto adListRowTitleBold']").find_element(By.TAG_NAME,'a').get_attribute("href")
                except:
                    URL='N/A'
            try:
                Auctioneer=prod.find_element(By.CSS_SELECTOR,"div[class='adListRow_mobile_userContainerScreenName']").text
            except:
                Auctioneer = 'N/A'
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"div[class='adListRow_mobile_userLocation']").text
            except:
                Locatio='N/A'
            Lot_No='N/A'                
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'           
            data.append([Img_URL,Item_Name,URL,Auctioneer,Location,Lot_No,imageName]) 
        try:            
            driver.get("https://touch.bismanonline.com/content/action/Search?pager=1&doSearch=True&&app_p="+str(lo+2))
            time.sleep(10)
        except:
            pass
    if len(data)==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','Item_Name','URL','Auctioneer','Location','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','Item_Name','URL','Auctioneer','Location','Lot_No','imageName'])         
        datadf=datadf[datadf['Item_Name']!='']
        datadf.to_csv(os.path.join(rawdataFloderpath,'bismanonline_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Lot_No','Auction_Type','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'bismanonline_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]
    

    