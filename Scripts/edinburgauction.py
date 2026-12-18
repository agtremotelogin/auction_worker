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
def edinburgauction(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def getdescription(URL):
        driver.get(URL)
        time.sleep(3)
        if(driver.find_element_by_xpath("//*[@id='email-cta']/div/div/div[3]/button").text=='No thanks'):
            driver.find_element_by_xpath("//*[@id='email-cta']/div/div/div[3]/button").click()
        time.sleep(2)	
        Auction_Type="For Auction"
            
        try:
            Auctioneer=driver.find_element_by_xpath("//th[contains(text(), 'Auctioneer')]").find_element_by_xpath("..").text.replace('Auctioneer',"").strip()
        except:
            Auctioneer=""
        try:
            Location=driver.find_element_by_xpath("//th[contains(text(), 'Location')]").find_element_by_xpath("..").text.replace('Location',"").strip()
        except:
            Location=""
        try:
            AuctionDate=driver.find_element_by_xpath("//th[contains(text(), 'Date(s)')]").find_element_by_xpath("..").text.replace('Date(s)',"").strip()
        except:
            AuctionDate=""
        try:
            Lot_No=driver.find_element_by_xpath("//th[contains(text(), 'Lot #')]").find_element_by_xpath("..").text.replace('Lot #',"").strip()
        except:
            Lot_No=""
        try:
            Description="\""+removeSpecialChars(driver.find_element_by_xpath("//th[contains(text(), 'Description')]").find_element_by_xpath("..").text.replace('Description',"").strip())+"\""
        except:
            Description=""                        
        return pd.Series([Auction_Type,Auctioneer,Location,AuctionDate,Lot_No,Description])    
    driver.get("https://www.edinburgauction.com/")
    time.sleep(8)        
    driver.find_element_by_name("q").send_keys(keyword)
    time.sleep(3)
    driver.find_element_by_css_selector("button[type='submit']").click()
    time.sleep(8)
    if driver.find_elements_by_xpath("//td[contains(text(), 'There are no lots that match the search criteria. Please change your search criteria and try again.')]"):
        loops=0            
    else:  
        try:
            totalnoofitems=int(driver.find_element_by_id("lot-list_info").text.split('of')[1].split()[0].replace(',',''))
        except:
            totalnoofitems=int(driver.find_element_by_id("lot-list_info").text.split('of')[1].split()[0])
        itemsperpage=int(driver.find_element_by_id("lot-list_info").text.split('to')[1].split('of')[0].strip())
        loops=int(totalnoofitems/itemsperpage)+1
    time.sleep(3)	
    data=[]
    for loop in range(loops):        
        for item in driver.find_elements_by_css_selector("div[class='lot-tile col-md-3 col-lg-2 p-x-xs px-md-1']")[:-1]:
            Item_Name="\""+removeSpecialChars(item.find_element_by_css_selector("a[class='lot-number-lead lot-link remove-underline lot-title-ellipsis lot-preview-link']").text)+"\""
            #print(Item_Name)
            try:
                Img_URL=item.find_element_by_css_selector("div[class='img-thumbnail-container']").find_element_by_tag_name('img').get_attribute('src')
                print(Img_URL)			
            except:
                Img_URL='Not Available'
            URL=item.find_element_by_css_selector("a[class='lot-number-lead lot-link remove-underline lot-title-ellipsis lot-preview-link']").get_attribute("href")
            #print(URL)
            data.append([Item_Name,Img_URL,URL])
        try:
            driver.find_element_by_xpath("//li[@class='paginate_button next']/a[1]/span[1]").click()
            #driver.find_element_by_css_selector("li[class='paginate_button next']").find_element_by_tag_name('a').click()
            time.sleep(10)
        except:
            pass    
        
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Img_URL','URL'])	
        datadf.to_csv(os.path.join(rawdataFloderpath,'edinburgauction_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)	
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Auction_Type','Auctioneer','Location','AuctionDate','Lot_No','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf            
            datadf.to_csv(os.path.join(processeddataFloderpath,'edinburgauction_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 	
    