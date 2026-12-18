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
def centurionservice(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF): 
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Img_URL=driver.find_element_by_css_selector("a[class='MagicZoom']").find_element_by_tag_name('img').get_attribute('src')
            print("css",Img_URL)
        except:
            try:		
                Img_URL=driver.find_element_by_xpath("//*[@id='Zoom-1']/figure/img").get_attribute('src')
                print("path",Img_URL)
            except:	
                Img_URL='N/A'		
        try:
            Description="\""+removeSpecialChars(driver.find_element_by_css_selector("div[class='content ins_cnt description-info-content']").text.split('Description')[1].strip())+"\""
            print(Description)
        except:
            try:		
                Description="\""+removeSpecialChars(driver.find_element_by_xpath("//*[@id='lot-details-desc-info']/section/div/p").text.split('Description')[1].strip())+"\""
                #print(Description)
            except:	
                Description='N/A'
        Auction_Type = 'For Auction'			
        driver.find_element_by_css_selector("a[class='aucinfo']").click()
        time.sleep(2)
        try:
            Location=driver.find_element_by_xpath("//span[contains(text(), 'Equipment Address')]").find_element_by_xpath('..').text.split('Equipment Address |')[1].strip()
            print(Location)
        except:
            try:		
                Location=driver.find_element_by_css_selector("p[class='mb-0 handCursor']").text.strip()
            except:		
                Location='N/A'			
        try:
            AuctionDate=driver.find_element_by_xpath("//span[contains(text(), 'Live Webcast Auction')]").find_element_by_xpath('..').text.split('Live Webcast Auction |')[1].strip()
            print(AuctionDate)
        except:
            try:		
                AuctionDate=driver.find_element_by_xpath("//span[contains(text(), 'Timed Auction')]").find_element_by_xpath('..').text.split('Timed Auction |')[1].strip()
            except:		
                AuctionDate='N/A'	                       
        return pd.Series([Img_URL,Location,Auction_Type,AuctionDate,Description])	
    driver.get('https://bid.centurionservice.com/')
    time.sleep(10)
    driver.find_element_by_css_selector("li[class='search']").find_element_by_tag_name("a").click()
    time.sleep(3)	
    driver.find_element_by_id("txtSearch").send_keys(keyword)
    time.sleep(2)
    driver.find_element_by_css_selector("input[id='btnSearch']").click()
    time.sleep(10)
    totalnoofitemsonsite=0
    if driver.find_elements_by_xpath("//div[contains(text(), 'Your search had no results. Please try another search.')]"):
        totalnoofitemsonsite==0	
    else:
        try:
            print(driver.find_element_by_css_selector("div[class='page']").text)
            totalnoofitemsonsite=int(driver.find_element_by_css_selector("div[class='page']").text.split('of')[1].strip().split('.')[0])
        except:            
            totalnoofitemsonpage=int(driver.find_element_by_css_selector("div[class='page']").text.split()[1])
    print(totalnoofitemsonsite)
        #print(totalnoofitemsonpage)	
    if totalnoofitemsonsite==0:
        loops=0            
    else:
        loops=int(totalnoofitemsonsite/25)+1
    print(loops)            
    data=[]
    print(len(driver.find_elements_by_css_selector("li[class='item-block ']")))
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)	
        for prod in driver.find_elements_by_css_selector("li[class='item-block ']"):
            #actions.move_to_element(prod).perform()
            Lot_No=prod.find_element_by_css_selector("div[class='bdttle']").find_elements_by_tag_name('a')[0].text
            print(Lot_No)
            Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("span[class='sale_name']").text)+"\""
            print(Item_Name)
            '''try:
                Img_URL=prod.find_element_by_css_selector("div[class='d-flex justify-content-center image-wrapper']").find_element_by_tag_name('img').get_attribute('src')
                #print(Img_URL)
            except:
                Img_URL="N/A" '''               
            URL=prod.find_element_by_css_selector("div[class='bdttle']").find_elements_by_tag_name('a')[0].get_attribute('href')
            print(URL)
            Auctioneer='centurionservice'
            data.append([Item_Name,Lot_No,Auctioneer,URL])
        try:
            driver.find_element_by_xpath("//a[contains(text(), 'Next')]").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Lot_No','Auctioneer','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Lot_No','Auctioneer','URL'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'centurionservice_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Img_URL','Location','Auction_Type','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf   
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'centurionservice_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 			
