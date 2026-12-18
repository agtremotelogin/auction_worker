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
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars 
def josephfinn(keyword,siteLinkURL,lengthOfDataFrame,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()  
    '''def getdescription(URL):
        driver.get(URL)
        time.sleep(2)        
        driver.find_element_by_xpath("//*[@id='TableTop']/tbody/tr/td[2]/a").click()
        time.sleep(1)
        auctiondate=driver.find_element_by_xpath("//*[@id='Content']/table/tbody/tr[2]/td[2]").find_element_by_tag_name("p2").text
        location=driver.find_element_by_css_selector("//*[@id='Content']/table/tbody/tr[3]/td[2]/b/font").text.split('\n')[1]
        return pd.Series([auctiondate,location])'''	
    driver.get(siteLinkURL)
    time.sleep(10)
    data=[]
    readFiles=os.path.join(processeddataFloderpath,'thebranfordgroup'+'_'+keyword+'.csv')
    print(readFiles)	
    time.sleep(2)	
    linkCatalog=""
    lengthOfDataFrame=""
    FinalInsertedCountDF=""	
    try:
        linkCatalog=driver.find_element_by_css_selector("li[id='register-a']").text.split('\n')[0].strip()
        catalogURL=driver.find_element_by_css_selector("li[id='register-a']").find_element_by_tag_name('a').get_attribute('href')
        auctionSiteURLlen = catalogURL.find("josephfinn")
    except:	
        linkCatalog="" 
        loops=0            		
    print(linkCatalog)
    if (linkCatalog=='View Catalog') and (auctionSiteURLlen>0):
        searchPageURL=driver.find_element_by_css_selector("li[id='register-a']").find_element_by_tag_name('a').get_attribute('href')
        time.sleep(2)
        driver.get(searchPageURL)
        time.sleep(7)		
        if driver.find_element_by_xpath("//*[@name='searchform']/input[2]"):
            extractAuctioneer=driver.find_element_by_css_selector("td[class='atitle']").text
            extractAuctionDate=driver.find_element_by_css_selector("td[class='adatetime']").text
            extractLocation=driver.find_element_by_css_selector("td[class='alocation']").text
            time.sleep(2)			
            driver.find_element_by_css_selector("input[name='keyword']").send_keys(keyword)
            time.sleep(5)	
            driver.find_element_by_css_selector("input[name='search']").click()
            time.sleep(10)
        else:
            loops=0
        if driver.find_elements_by_xpath("//p[contains(text(), 'No data found.  Try another search.')]"):
            totalNoOfItemsInPage=0
            loops=0
        else:
            totalNoOfItemsInPage=int(driver.find_element_by_css_selector("td[class='searchinfo']").text.split('(')[1].split()[0])
            itemsperpage=50
            print(totalNoOfItemsInPage)
            loops=int(totalNoOfItemsInPage/itemsperpage)+1
    else:
        loops=0	            
    data=[] 
    for loop in range(loops):
        print(len(driver.find_element_by_id("DataTable").find_element_by_tag_name('tbody').find_elements_by_css_selector("tr[valign='top']")))
        for item in driver.find_element_by_id("DataTable").find_element_by_tag_name('tbody').find_elements_by_css_selector("tr[valign='top']"):
            lotNumber=item.find_elements_by_tag_name('td')[0].find_element_by_tag_name('a').text
            URL=item.find_elements_by_tag_name('td')[0].find_element_by_tag_name('a').get_attribute('href')
            Img_URL=item.find_elements_by_tag_name('td')[1].find_element_by_tag_name('img').get_attribute('src')
            Item_Name="\""+removeSpecialChars(item.find_elements_by_tag_name('td')[2].text)+"\""
            Description="\""+removeSpecialChars(item.find_elements_by_tag_name('td')[2].text)+"\""
            Auction_Type='For Auction'
            Location=extractLocation
            AuctionDate=extractAuctionDate
            Auctioneer=extractAuctioneer
            Lot_No=lotNumber+'_'+Auctioneer	
            data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
            
        try:
            driver.find_element_by_link_text("Next page").click()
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
        datadf.to_csv(os.path.join(processeddataFloderpath,'josephfinn_'+keyword+'.csv'),index=False)
        driver.close()
    return [len(lengthOfDataFrame),FinalInsertedCountDF]