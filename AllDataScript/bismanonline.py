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
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def bismanonline(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No=driver.find_element(By.CSS_SELECTOR,"div[class='BMOAVSection1-adNumber-a']").text.split("#")[1]
        except:
            Lot_No='N/A'
        Auction_Type='For Sale'
        
        try:
            AuctionDate=driver.find_element(By.ID,"BMOAvSection1-AdOptionValueExpiresDrop").text
        except:
            AuctionDate='N/A'
        try:
            Description="\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='BMOAVSection1-descriptionBox-a']").text)+"\""
        except:
            Description='N/A'            
        return pd.Series([Lot_No,Auction_Type,AuctionDate,Description])
    driver.get("https://touch.bismanonline.com/content/action/Search?q=")
    time.sleep(10)
    WebDriverWait(driver, 55).until(expected_conditions.presence_of_element_located((By.ID, "mobTipsBox")))   
    time.sleep(20)    
    totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"span[class='bmoSearchResultsHeader_ResultCount']").text)
    if totalNoOfItemsOnSite==0:
        loopNoOfTime=0
    else:
        loopNoOfTime=int(totalNoOfItemsOnSite/30)+1    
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
                URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='bmoAdListRow_title_bigSinglePhoto']").find_element(By.TAG_NAME,'a').get_attribute("href"))
            except:
                try:
                    URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR,"div[class='bmoAdListRow_title_bigSinglePhoto adListRowTitleBold']").find_element(By.TAG_NAME,'a').get_attribute("href"))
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
            if URL !='Available':                  
                data.append([Img_URL,Item_Name,URL,Auctioneer,Location])
            else:
                pass            
        try:            
            driver.get("https://touch.bismanonline.com/content/action/Search?pager=1&doSearch=True&&app_p="+str(lo+2))
            time.sleep(10)
        except:
            pass
    if loopNoOfTime==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','Item_Name','URL','Auctioneer','Location'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','Item_Name','URL','Auctioneer','Location'])         
        datadf=datadf[datadf['Item_Name']!='']        
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Lot_No','Auction_Type','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    

    