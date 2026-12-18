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
from csv import writer
import csv
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars 
def clubbid(keyword,siteLinkURL,lengthOfDataFrame,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    siteAuctionLinkURL=siteLinkURL.split('_')[0]
    auctionName=siteLinkURL.split('_')[1]
    driver.get(siteAuctionLinkURL)
    readFiles=os.path.join(processeddataFloderpath,'clubbid'+'_'+keyword+'.csv')
    time.sleep(1)
    driver.find_element_by_id("lb-search-field").send_keys(keyword)
    time.sleep(2)	
    driver.find_element_by_css_selector("input[name='submit']").click()
    time.sleep(10)		
    lengthOfDataFrame=""
    FinalInsertedCountDF=""    
    if driver.find_elements_by_xpath("//div[contains(text(), 'No items were found using the term')]"):
        totalnoofitems=0
        loops=0
    else:
        totalnoofitems=int(driver.find_element_by_css_selector("div[class='flash_msg nopop']").text.split()[0])
        loops=int(totalnoofitems/96)+1

    data=[]
    for lo in range(loops):        
        for prod in driver.find_element_by_css_selector("div[class='gallery']").find_elements_by_css_selector("div[itemtype='http://schema.org/Offer']"):
            Img_URL=prod.find_element_by_css_selector("img[itemprop='image']").get_attribute('src')
            URL=prod.find_element_by_css_selector("a[itemprop='url']").get_attribute('href')
            Lot_Number=prod.find_element_by_css_selector("a[itemprop='url']").text.split("#")[1]
            Lot_No=Lot_Number+'_'+auctionName
            try:
                AuctionDateText=driver.find_element_by_xpath("""//*[@id="lsidebar"]/div/div[4]/div/div[4]""").text.split('between')[0].strip().split(',')[1:]        
            except:
                try:
                    AuctionDateText=driver.find_element_by_xpath("""//*[@id="lsidebar"]/div/div[4]/div/div[3]""").text.split('at')[0].strip().split(',')[1:]
                except:			
                    AuctionDateText=""     
            date_time_str =  ' '.join(map(str,AuctionDateText)).strip()
            print("date_time_str",date_time_str)  
            AuctionDate =""            
            try:			
                AuctionDate =datetime.strptime(date_time_str, '%B %d %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate =datetime.strptime(date_time_str, '%b %d %Y').strftime('%m/%d/%Y')			
            print("AuctionDate",AuctionDate)
            try:
                Location=driver.find_element_by_css_selector("span[itemprop='streetAddress']").text+' '+driver.find_element_by_css_selector("span[itemprop='addressLocality']").text+' '+driver.find_element_by_css_selector("span[itemprop='addressRegion']").text+' '+driver.find_element_by_css_selector("span[itemprop='postalCode']").text
            except:            
                Location="N/A"            
            Description="\""+removeSpecialChars(prod.find_element_by_css_selector("b[itemprop='name']").text)+"\""
            Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("b[itemprop='name']").text)+"\""
            Auction_Type="For Auction"
            Auctioneer="Clubbid"+'_'+auctionName
            data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
        try:
            driver.find_element_by_link_text("Next Page").click()
            time.sleep(5)
        except:
            pass
        
    if loops==0 or len(data)==0:
        driver.close()
    else:        	
        datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])	
        datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]            
        FinalInsertedCountDF=datadf	
        lengthOfDataFrame=datadf		
        datadf.to_csv(os.path.join(processeddataFloderpath,'clubbid_'+keyword+'.csv'),index=False)
        driver.close()
    return [len(lengthOfDataFrame),FinalInsertedCountDF]		
    
    