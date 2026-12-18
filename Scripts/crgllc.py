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
import csv
from csv import writer
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars 
def crgllc(keyword,siteLinkURL,lengthOfDataFrame,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()  
    
    driver.get(siteLinkURL)
    time.sleep(10)
    data=[]
    readFiles=os.path.join(processeddataFloderpath,'crgllc'+'_'+keyword+'.csv')
    print(readFiles)	
    time.sleep(2)	
    linkCatalog=""
    lengthOfDataFrame=""
    FinalInsertedCountDF=""    	
    try:
        driver.find_element_by_xpath("//*[@class='sin-auc-wrap']/div[1]/div[1]/div[5]").click()
        time.sleep(2)		
        linkCatalog=driver.find_element_by_xpath("//*[@class='sin-auc-wrap']/div[1]/div[1]/div[5]/div[2]/a").text
        catalogURL=driver.find_element_by_xpath("//*[@class='sin-auc-wrap']/div[1]/div[1]/div[5]/div[2]/a").get_attribute('href')
        auctionSiteURLlen = catalogURL.find("crgllc")
    except:	
        linkCatalog="" 
        loops=0            		
    print(linkCatalog)	
    if (linkCatalog=='View Catalog & Register to Bid Online') and (auctionSiteURLlen>0):
        searchPageURL=driver.find_element_by_xpath("//*[@class='sin-auc-wrap']/div[1]/div[1]/div[5]/div[2]/a").get_attribute('href')
        time.sleep(2)
        driver.get(searchPageURL)
        time.sleep(7)		
        if driver.find_element_by_xpath("//*[@class='twelve wide field ui fluid category search']/input[1]"):
            extractAuctioneer=driver.find_element_by_css_selector("a[class='ui large header']").text
            print(extractAuctioneer)
            #extractAuctionDate=driver.find_element_by_css_selector("div[class='auction-dates-list']").text
            #extractLocation=driver.find_element_by_css_selector("td[class='alocation']").text
            actions = ActionChains(driver)
            time.sleep(2)	
            #actions.move_to_element(driver.find_element_by_css_selector("div[class='twelve wide field ui fluid category search']").find_element_by_tag_name('input')).perform()			
            driver.find_element_by_css_selector("div[class='twelve wide field ui fluid category search']").find_element_by_tag_name('input').send_keys(keyword)
            time.sleep(3)	
            driver.find_element_by_css_selector("div[class='twelve wide field ui fluid category search']").find_element_by_tag_name('button').click()
            time.sleep(10)
            actions.move_to_element(driver.find_elements_by_css_selector("div[class='ui small header']")[1]).perform()	
            time.sleep(1)
            try:
                totalNoOfItemsInPage=int(driver.find_element_by_xpath("//*[@class='ui stackable three column grid']/div[2]/div[1]").text.split('found ')[1].split()[0])		
            except:		
                try:
                    totalNoOfItemsInPage=int(driver.find_element_by_xpath("//*[@class='ui stackable two column grid']/div[1]/div[1]").text.split('found ')[1].split()[0])
                except:	
                    totalNoOfItemsInPage=0                    
            print(totalNoOfItemsInPage)
            if totalNoOfItemsInPage==0:
                loops=0
            else:            
                itemsperpage=60
                print(totalNoOfItemsInPage)
                loops=int(totalNoOfItemsInPage/itemsperpage)+1
        else:
            loops=0
    else:
        loops=0	            
    data=[] 
    for loop in range(loops):
        print(len(driver.find_elements_by_css_selector("div[class='column lot-grid-column']")))
        for item in driver.find_elements_by_css_selector("div[class='column lot-grid-column']"):
            lotNumber=item.find_element_by_css_selector("div[class='meta lot-number']").text
            URL=item.find_element_by_css_selector("a[class='header lot-grid-header']").get_attribute('href')
            try:
                Img_URL=item.find_element_by_css_selector("img[class='lot-grid-image']").get_attribute('src')
            except:
                try:
                    Img_URL=item.find_element_by_css_selector("img[name='lot-image']").get_attribute('src')
                except:
                    Img_URL="N/A"
            print(Img_URL)
            Item_Name="\""+removeSpecialChars(item.find_element_by_css_selector("a[class='header lot-grid-header']").text)+"\""
            print(Item_Name)			
            Description="\""+removeSpecialChars(item.find_element_by_css_selector("a[class='header lot-grid-header']").text)+"\""
            print(Description)			
            Auction_Type='Online Auction'
            Location=item.find_element_by_css_selector("span[class='meta content']").text.split('location:')[1].strip()
            print(Location)			
            AuctionDate=item.find_element_by_css_selector("div[class='item auction-date']").text
            print(AuctionDate)			
            Auctioneer=extractAuctioneer
            Lot_No=lotNumber+'_'+Auctioneer	
            print(Lot_No)			
            data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
            
        try:
            driver.find_element_by_link_text(">").click()
            time.sleep(3)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        print("file not exist")
        datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])
        datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]            
        FinalInsertedCountDF=datadf	
        lengthOfDataFrame=datadf			
        datadf.to_csv(os.path.join(processeddataFloderpath,'crgllc_'+keyword+'.csv'),index=False)
        driver.close()
    return [len(lengthOfDataFrame),FinalInsertedCountDF]