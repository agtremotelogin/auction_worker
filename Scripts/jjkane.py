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
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars
def jjkane(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location = driver.find_element_by_xpath("//span[contains(text(), 'Equipment Location:')]").find_element_by_xpath('..').text.strip()
        except:
            try:
               Location = driver.find_element_by_css_selector("ul[class='general-info']").find_elements_by_tag_name("li")[2].text.strip()
            except: 
               Location = 'N/A'			
        #print(Location)		
        Auction_Type ='For Auction'
        #print(Auction_Type)				
        try:
            AuctionDate = driver.find_element_by_xpath("//span[contains(text(), 'Auction Date:')]").find_element_by_xpath('..').text.split(":")[1].strip()
        except:
            try:
               AuctionDate = driver.find_element_by_css_selector("ul[class='general-info']").find_elements_by_tag_name("li")[1].text.split(":")[1].strip()
            except: 
               AuctionDate = 'N/A'	
        #print(AuctionDate)				   
        return pd.Series([Location, AuctionDate,Auction_Type])
    driver.get("https://www.jjkane.com/")
    time.sleep(10)
    driver.find_element(By.ID, 'desktop-search').send_keys(keyword)
    time.sleep(5)
    driver.find_element(By.ID, 'submitKeywordSearchButton').click()
    time.sleep(5)
    try:
        totalNoOfItemsOnSite = int(
            driver.find_elements_by_css_selector("span[class='search-result-count']")[0].text.strip())
        loopNoOfTime = int(totalNoOfItemsOnSite / 6) + 1
    except:
            totalNoOfItemsOnSite = 0
            loopNoOfTime = 0
    data = []
    for lo in range(loopNoOfTime):
        actions = ActionChains(driver)
        time.sleep(5)
        noofprod1 = len(driver.find_elements_by_css_selector("ol[class='ais-Hits-list']")[0].find_elements_by_css_selector("li[class='ais-Hits-item']"))
        print(noofprod1)
        for prod in driver.find_elements_by_css_selector("ol[class='ais-Hits-list']")[0].find_elements_by_css_selector("li[class='ais-Hits-item']"):
            actions.move_to_element(prod).perform()
            try:
               Img_URL = prod.find_element_by_css_selector("img[class^='lazy img-fluid']").get_attribute('src')
            except: 
                Img_URL =" "  
            #print(Img_URL)                
            Item_Name = "\""+removeSpecialChars(prod.find_element_by_css_selector("h5[class='list-title mt-3 mt-md-0']").find_element_by_tag_name('a').text.strip())+"\""
            #print(Item_Name)
            try:
                Description = "\""+removeSpecialChars(prod.find_element_by_css_selector("li[class='my-3']").text.strip())+"\""
                #print(Description) 
            except: 
                try:            
                    Description = "\""+removeSpecialChars(prod.find_element_by_css_selector("li[class='mt-3']").text.strip())+"\""
                    #print(Description) 
                except:  
                    Description =" "
            URL = prod.find_element_by_css_selector("h5[class='list-title mt-3 mt-md-0']").find_element_by_tag_name("a").get_attribute('href')
            #print(URL)            
            Auctioneer = "jjkane"
            Lot_No = prod.find_element_by_css_selector("ul[class='list-unstyled item-info']").find_elements_by_tag_name("li")[1].text.strip()
            #print(Lot_No)	
            data.append([Lot_No, Item_Name, Description, Auctioneer, URL, Img_URL])
        try:
            driver.find_element_by_css_selector("a[aria-label='Next']").click()
            Print("Next")
            time.sleep(5)
        except:
            pass
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Auctioneer', 'URL', 'Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name', 'Description', 'Auctioneer', 'URL', 'Img_URL'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'jjkane_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Location', 'AuctionDate','Auction_Type']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'jjkane_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 