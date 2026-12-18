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
def westauction(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_element_by_id("aucaddress").text
        except:
            Location='N/A'
        try:
            Description="\""+removeSpecialChars(driver.find_element_by_id("description").text)+"\""
        except:
            Description='N/A'
        try:
            AuctionDate=driver.find_element_by_xpath("""//*[@id="item-detail"]/div/table/tbody[1]/tr/td/b""").text.split('starts')[1].strip()
        except:
            AuctionDate='N/A'
        Auction_Type='For Auction'                        
        return pd.Series([Location,Description,AuctionDate,Auction_Type])        
    driver.get("https://www.westauction.com/")
    time.sleep(5)    
    driver.find_element_by_id("search-string").send_keys(keyword)    
    driver.find_element_by_css_selector("input[name='itemsearch']").click()
    time.sleep(5)    
    if driver.find_elements_by_xpath("//div[contains(text(), 'No items were found using the term')]"):
        totalNoOfItemsOnSite=0
        loopNoOfTime=0
    else:
        totalNoOfItemsOnSite=int(driver.find_element_by_css_selector("div[class='flash_msg nopop']").text.split()[0])
        loopNoOfTime=int(totalNoOfItemsOnSite/60)+1    
    data=[]
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements_by_css_selector("div[itemtype='http://schema.org/Offer']"):
            Lot_No=prod.find_element_by_css_selector("a[itemprop='url']").text
            URL=prod.find_element_by_css_selector("a[itemprop='url']").get_attribute('href')
            Img_URL=prod.find_element_by_css_selector("img[itemprop='image']").get_attribute('src')
            Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("b[itemprop='name']").text)+"\""
            Auctioneer='westauction'
            imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)            
            data.append([Lot_No,URL,imageName,Img_URL,Item_Name,Auctioneer])
        try:
            driver.find_element_by_link_text("Next Page").click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','imageName','Img_URL','Item_Name','Auctioneer'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','imageName','Img_URL','Item_Name','Auctioneer'])      
        datadf.to_csv(os.path.join(rawdataFloderpath,'westauction_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Location','Description','AuctionDate','Auction_Type']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'westauction_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    
    