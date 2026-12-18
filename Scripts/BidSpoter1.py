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
from filterScripts import filterdataframe,removeSpecialChars
def BidSpoter(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(3)
        try: 
            Lot_No = driver.find_element_by_css_selector("p[class='lot-number']").text
        except:
            Lot_No = ""
        try: 
            Description="\""+removeSpecialChars(driver.find_elements_by_css_selector("div[class='tinyMCEContent translate']")[1].text)+"\""
            #print("First",Description) 
        except:
            Description= ""            
        return pd.Series([Lot_No,Description])    
    driver.get("https://www.bidspotter.com/en-us")
    driver.find_element_by_id("main-search-term").send_keys(keyword)
    driver.find_element_by_id("main-search_btn").click()
    time.sleep(5)
    totalNoOfItemsOnSite=int(driver.find_element_by_css_selector("div[class='listing-page-header']").text.split('found')[1].split()[0])
    if(totalNoOfItemsOnSite>0):
        loopNoOfTime=int(totalNoOfItemsOnSite/60)+1
    else:
        loopNoOfTime=totalNoOfItemsOnSite  
    print(loopNoOfTime)
    data=[]
    lengthOfDataFrame = ''
    for lo in range(loopNoOfTime):
        actions = ActionChains(driver)
        time.sleep(5)
        print(lo)
        for prod in driver.find_element_by_id("results").find_elements_by_css_selector("article[class^='panel item ']"):
            #print(prod.find_element_by_css_selector("div[class='lot-header']").find_element_by_tag_name("a").text)
            Img_URL=prod.find_element_by_tag_name("img").get_attribute('src')
            Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("span[class='lot-title']").text)+"\""
            if (Item_Name==''):
                Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='lot-header']").find_element_by_tag_name("a").text)+"\""
            else:
                pass
            #print(Item_Name)            
            URL=prod.find_element_by_css_selector("div[class='lot-header']").find_element_by_tag_name("a").get_attribute('href')
            Auctioneer=prod.find_element_by_css_selector("div[class='byline client-url']").text
            try:
                Location=prod.find_element_by_css_selector("span[class='lotlocation']").text.split("Location:")[1].strip()
            except:
                Location="N/A"            
            #Description="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='description']").find_element_by_tag_name("p").text)+"\""
            Auction_Type="Not Available"
            try:
                timeout=prod.find_element_by_css_selector("div[class='date countdown auctionCatalogueData']").text
                if 'Ends in' in timeout:
                    AuctionDate=str(datetime.now() + timedelta(hours=int(timeout.split('in')[1].split()[0][:-1]))).split()[0]
                else:
                    try:
                        AuctionDate=timeout.split(":")[1].strip()
                    except:
                        AuctionDate=timeout.split("opens")[1].strip()     
            except:
                try:
                    AuctionDate=prod.find_element_by_css_selector("div[class='date']").text.split(":")[1].strip()
                except:
                    AuctionDate=str(datetime.now()).split()[0]
            data.append([Item_Name,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
        try:
            driver.find_element_by_css_selector("a[class='next']").click()
        except:
            try:
                if(lo<loopNoOfTime):
                    driver.get("https://www.bidspotter.com/en-us/search-results?searchterm="+"+".join(keyword.split())+"&page="+str(lo+2))
                    time.sleep(5)
                else: 
                    pass               
            except:
                 pass           
    if loopNoOfTime==0:
        pass
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL'])
        print("lengthOfDataFrame",len(lengthOfDataFrame))
        datadf.to_csv(os.path.join(rawdataFloderpath,'bidSpotter_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        print("lengthOfdatadf",len(datadf))        
        if len(datadf)==0:
            driver.close()
        else: 
            datadf[['Lot_No','Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'bidSpotter_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount)]
    