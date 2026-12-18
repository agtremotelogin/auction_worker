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
import sys
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars
def slapsale(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Lot_No=driver.find_element_by_xpath("//span[contains(text(), 'Lot #')]").text.split(',')[0]
        except:
            Lot_No='N/A'
        try:
            Location=driver.find_element_by_css_selector("label[for='Location']").find_element_by_xpath("..").find_element_by_xpath("..").text.split('Location\n')[1]
        except:
            Location='N/A'
        try:
            Auctioneer=driver.find_element_by_xpath("//span[contains(text(), 'Seller:')]").text.split('Seller:')[1].strip()
        except:
            Auctioneer='N/A'
        try:
            AuctionDate=driver.find_element_by_css_selector("span[ng-bind-html='vm.timeLeft']").text
        except:
            AuctionDate='N/A'
        try:
            Description="\""+removeSpecialChars(driver.find_element_by_css_selector("label[for='DescShort']").find_element_by_xpath("..").find_element_by_xpath("..").text)+"\""
        except:
            Description='N/A'
        return pd.Series([Lot_No,Location,Auctioneer,AuctionDate,Description])
    driver.get("https://www.slapsale.com/ss/#!/auctions")
    time.sleep(10)
    driver.find_element_by_css_selector("input[ng-model='vm.searchText']").send_keys(keyword)
    driver.find_element_by_css_selector("button[class='btn btn-default']").click()
    time.sleep(5)
    totalNoOfItemsOnSite=int(driver.find_element_by_css_selector("div[class='items-per-page-margin ng-binding']").text.split('of')[1].strip())    
    if totalNoOfItemsOnSite==0:
        loopNoOfTime=0
    else:
        loopNoOfTime=int(totalNoOfItemsOnSite/100)+1
    data=[]
    for lo in range(loopNoOfTime):
        for prod in driver.find_elements_by_css_selector("div[class='row ng-scope']"):
            Img_URL=prod.find_element_by_css_selector("div[class='ui-grid-cell-contents']").find_element_by_tag_name('img').get_attribute('src')
            URL=prod.find_element_by_css_selector("div[class='ui-grid-cell-contents']").find_element_by_tag_name('a').get_attribute('href')
            Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='margin-top-5 margin-bottom-20']").text)+"\""
            Auction_Type='For Auction'
            data.append([Img_URL,URL,Item_Name,Auction_Type])            
    if loopNoOfTime==0:
            driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'slapsale_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Lot_No','Location','Auctioneer','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf		
            datadf.to_csv(os.path.join(processeddataFloderpath,'slapsale_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 