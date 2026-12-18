import os
import time
#os.chdir(r'C:\\Users\\admin')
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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder

def collarcityauctionsonline(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):  
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()	
    def getdescription(URL):
        driver.get(URL)
        #WebDriverWait(driver, 30).until(expected_conditions.presence_of_element_located((By.ID, "lot-detail-content-container")))
        time.sleep(2)
        try:
            AuctionDate=driver.find_element_by_xpath("//b[contains(text(), 'Begins:')]").find_element_by_xpath('..').text.split('Begins:')[1].split('Location:')[0].strip()
        except:
            try:
                AuctionDate=driver.find_element_by_xpath("//strong[contains(text(), 'Closes On')]").find_element_by_xpath('..').text.strip()
            except:	
                AuctionDate='N/A'			
        #print("AuctionDate",AuctionDate)
        try:
            Location=driver.find_element_by_xpath("//b[contains(text(), 'Begins:')]").find_element_by_xpath('..').text.strip().split('Location:')[1].split('Preview:')[0].strip()
        except:
            try:		
                Location=driver.find_element_by_xpath("//b[contains(text(), 'Location Of Items:')]").find_element_by_xpath('..').text.split('Location Of Items:')[1].split('Removal:')[0].strip()
            except:	
                Location="N/A"
        #print("Location",Location)        
        try:
            Description="\""+removeSpecialChars(driver.find_element_by_xpath("//h2[contains(text(), 'Item Details:')]").find_element_by_xpath('..').text.split('Inspection:')[0])+"\""
        except:
            try:		
                Description="\""+removeSpecialChars(driver.find_element_by_css_selector("//[@id='navtabletopleft']/div[1]/table[2]/tbody/tr[3]/td/table/tbody/tr/td/p[1]").text.split('Inspection:')[0])+"\""
            except:	
                Description="N/A"			
        #print("Description",Description)        
        return pd.Series([Location,AuctionDate,Description])	
    driver.get('https://www.collarcityauctionsonline.com/')
    time.sleep(10)
    try:
        time.sleep(10)
        driver.find_element_by_css_selector("button[class='ctct-popup-close js-popup-close']").click() 
    except:
        pass	
    driver.find_element_by_name("keyword").send_keys(keyword)
    time.sleep(6)	
    driver.find_element_by_id("button3").click()
    time.sleep(6)
    data=[]	
    if driver.find_elements_by_xpath("//td[contains(text(), 'Items not found.')]"):
        driver.close()
    else:
        for prod in driver.find_element_by_css_selector("table[class='catalogtable']").find_elements_by_tag_name('tr')[1:]:
            Lot_No=prod.find_elements_by_tag_name('td')[1].find_element_by_tag_name('a').text
            #print(Lot_No)			
            Img_URL=prod.find_elements_by_tag_name('td')[0].find_element_by_tag_name('img').get_attribute('src')
            #print(Img_URL)
            URL=prod.find_elements_by_tag_name('td')[1].find_element_by_tag_name('a').get_attribute('href')
            #print(URL)				
            Item_Name="\""+removeSpecialChars(prod.find_elements_by_tag_name('td')[2].find_element_by_tag_name('a').text)+"\""
            #print(Item_Name)				
            Auctioneer=prod.find_elements_by_tag_name('td')[3].find_element_by_tag_name('a').text
            #print(Auctioneer)			
            Auction_Type='For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Img_URL,URL,Item_Name,Auctioneer,Auction_Type,imageName])
            
        if len(data)==0:
            driver.close()
        else:
            datadf=pd.DataFrame(data,columns=['Lot_No','Img_URL','URL','Item_Name','Auctioneer','Auction_Type','imageName'])
            lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Img_URL','URL','Item_Name','Auctioneer','Auction_Type','imageName'])			
            datadf.to_csv(os.path.join(rawdataFloderpath,'collarcityauctionsonline_'+keyword+'.csv'),index=False)		
            datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
            if len(datadf)==0:
                driver.close()
            else:				
                datadf[['Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
                datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
                FinalInsertedCount=datadf   
                FinalInsertedCountDF=datadf	                
                datadf.to_csv(os.path.join(processeddataFloderpath,'collarcityauctionsonline_'+keyword+'.csv'),index=False)
                driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]				