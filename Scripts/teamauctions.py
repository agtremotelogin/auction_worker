import os
import time
from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import pandas as pd
import re
from selenium.webdriver.common.action_chains import ActionChains
import numpy as np
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from datetime import datetime
from datetime import timedelta
import glob
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
options = Options()
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from path import Path
import logging
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def teamauctions(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):  
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_element_by_xpath("//dt[contains(text(), 'Location:')]").find_element_by_xpath("..").text.split('Location:')[1].strip()
            #print(Location)
        except:
            try:
                Location=driver.find_element_by_xpath("//dt[contains(text(), 'Location:')]").find_element_by_xpath("..").text
            except:
                Location="N/A"               
        try:
            Auctioneer=driver.find_element_by_xpath("//dt[contains(text(), 'Contact:')]").find_element_by_xpath("..").text.split('Location:')[0]
            #print(Auctioneer)
        except:
            Auctioneer='teamauctions'
                        
        return pd.Series([Location,Auctioneer])	
    driver.get('https://www.teamauctions.com/')
    time.sleep(10)
    driver.find_element_by_id("txtSearch").send_keys(keyword)
    time.sleep(5)	
    driver.find_element_by_css_selector("button[id='btnRun']").click()
    time.sleep(10)
    data=[]
    if ((driver.find_element_by_css_selector("ul[class='tabNav mResTabNav']").text != '') and (driver.find_element_by_css_selector("a[class='mResTabAnchor mResTabAccordA']").text.split()[0] == 'UPCOMING')):
        #print(len(driver.find_element_by_css_selector("div[class='search_grid-container']").find_elements_by_tag_name('a')))
        for prod in driver.find_element_by_css_selector("div[class='search_grid-container']").find_elements_by_tag_name('a'):
            #actions.move_to_element(prod).perform()
            Lot_No=prod.find_element_by_css_selector("span[class='id-num']").text
            Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='cat-name']").find_element_by_tag_name('h4').text)+"\""
            print(Item_Name)
            Description="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='cat-name']").find_element_by_tag_name('h4').text)+"\""
            Img_URL=prod.find_element_by_css_selector("div[class='cat-pics']").find_element_by_tag_name('img').get_attribute('src')
            #print(Img_URL)
            AuctionDate=prod.find_element_by_css_selector("p[class='b red']").text
            #print(AuctionDate)	
            Auction_Type='For Auction'	
               
            URL=prod.get_attribute('href')
            #print(URL)
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Description,AuctionDate,Auction_Type,Img_URL,URL,imageName])
    else: 
        pass
		
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','AuctionDate','Auction_Type','Img_URL','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Description','AuctionDate','Auction_Type','Img_URL','URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'teamauctions_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','Auctioneer']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'teamauctions_'+keyword+'.csv'),index=False)
            driver.close()     
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]