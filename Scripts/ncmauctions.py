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
def ncmauctions(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window() 
	
    def getdescription(URL):
        driver.get(URL)
        time.sleep(5)
        try:
            AuctionDate = driver.find_element_by_css_selector("div[class='ten wide column bidding-countdown type-timed bidding-open']").text
            print(AuctionDate)
        except:
            AuctionDate="N/A"
        try:
            Location=driver.find_element_by_css_selector("div[class='ten wide column']").text
        except:
            Location="N/A"
            
                        
        return pd.Series([AuctionDate,Location])	

    driver.get("https://bidonline.ncmauctions.co.uk/auctions")
    time.sleep(10)
    driver.find_element_by_css_selector("input[id='header-search']").send_keys(keyword)
    time.sleep(1)
    driver.find_element_by_css_selector("button[class='ui primary button mobile hidden']").click()
    time.sleep(10)
    #print(driver.find_element_by_css_selector("div[class='ui read-only checkbox']").find_element_by_tag_name('label').text)
    try:
        totalnoofitemsonsite=int(driver.find_element_by_css_selector("div[class='ui read-only checkbox']").find_element_by_tag_name('label').text.split('(')[1].split(')')[0])
        print(totalnoofitemsonsite)
    except:
        totalnoofitemsonsite=int(driver.find_element_by_css_selector("div[class='ui message']").text.split()[2])
        print(totalnoofitemsonsite)
    if totalnoofitemsonsite==0:
        loops=0            
    else:
        loops=int(totalnoofitemsonsite/60)+1
        driver.find_element_by_css_selector("a[id='lot-list-view-list']").click()
        time.sleep(5)
    #print(loops)
    data = []
    for lo in range(loops):
        print(len(driver.find_elements_by_css_selector("div[class^='ui grid vertically divided stackable lot-list-item auction-timed']")))
        for prod in driver.find_elements_by_css_selector("div[class^='ui grid vertically divided stackable lot-list-item auction-timed']"): 
            #actions.move_to_element(prod).perform()
            try:
                Img_URL=prod.find_element_by_css_selector("img[name='lot-image']").get_attribute('src')
            except:	
                Img_URL="N/A"			
            #print(Img_URL)
            Lot_No = prod.find_element_by_css_selector("div[class='ui small header lot-number-header']").text
            #print(Lot_No)
            Item_Name = "\""+removeSpecialChars(prod.find_element_by_css_selector("a[name='lot-title']").text)+"\""
            #print(Item_Name)		
            URL = prod.find_element_by_css_selector("a[name='lot-title']").get_attribute('href')			
            Description= "\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='description lot-description']").text)+"\""
            #print("url=", URL)
            Auctioneer = "ncmauctions"			
            Auction_Type ='For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Img_URL,Description,Auction_Type,Item_Name,Lot_No, URL, Auctioneer,imageName])
        try:
            #driver.find_elements_by_xpath("//a[contains(text(), '>')]").click()
            #driver.find_element_by_css_selector("div[class='ui mini pagination menu mobile hidden']").find_element_by_class_name("icon item").click()
            actions = ActionChains(driver)
            actions.move_to_element(driver.find_element_by_link_text(str(lo+2))).perform()
            driver.find_element_by_link_text(str(lo+2)).click()
			
            time.sleep(10)	
        except:
            pass
    if loops == 0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Img_URL','Description','Auction_Type','Item_Name','Lot_No', 'URL', 'Auctioneer','imageName'])
        lengthOfDataFrame= pd.DataFrame(data, columns=['Img_URL','Description','Auction_Type','Item_Name','Lot_No', 'URL', 'Auctioneer','imageName'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'ncmauctions_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf	              
            datadf.to_csv(os.path.join(processeddataFloderpath,'ncmauctions_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
