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
def industrialauctions(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()   
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(1)        
        driver.find_element_by_xpath("""/html/body/div[3]/div[1]/div/div/nav/ol/li[2]/a""").click()
        time.sleep(1)
        try:
            Location=driver.find_element_by_xpath("//div[contains(text(), 'Address')]").find_element_by_xpath("..").text            
        except:
            Location='N/A'        
        Auction_Type='For Auction'
                 
        return pd.Series([Auction_Type,Location])
    driver.get("https://www.industrial-auctions.com/")    
    driver.find_element_by_css_selector("input[name='q']").send_keys(keyword)    
    driver.find_element_by_css_selector("button[type='submit']").click()
    time.sleep(10)
    data=[]
    if driver.find_elements_by_css_selector("ul[class='item_listing list-unstyled']"):
        for prod in driver.find_element_by_css_selector("ul[class='item_listing list-unstyled']").find_elements_by_tag_name('li')[1:]:
            if prod.find_element_by_css_selector("div[class^='item-cell closing_date']").text.strip()=='Lot is closed':
                pass
            else:
                #print(prod.find_element_by_css_selector("div[class='title']").find_element_by_tag_name('a').text)
                Img_URL=prod.find_element_by_css_selector("div[class='preview_image']").find_element_by_tag_name('img').get_attribute('src')
                Lot_No=prod.find_element_by_css_selector("div[class='title']").find_element_by_tag_name('a').text.split(':')[0]
                Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='title']").find_element_by_tag_name('a').text.split(':')[-1])+"\""
                URL=prod.find_element_by_css_selector("div[class='title']").find_element_by_tag_name('a').get_attribute('href')
                Description="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='title']").find_element_by_tag_name('div').text)+"\""
                try:
                    AuctionDate=prod.find_element_by_css_selector("div[class='item-cell closing_date']").text.strip().split()[0]
                except:  
                    try:
                        AuctionDate=prod.find_element_by_css_selector("span[class='countdown-timer is-countdown']").text
                    except:
                        AuctionDate = 'N/A'
                print(AuctionDate)        
                Auctioneer='industrial-auctions'
                data.append([Img_URL,Lot_No,Item_Name,URL,Description,AuctionDate,Auctioneer])            
        if len(data)==0:
            driver.close()
        else:
            datadf=pd.DataFrame(data,columns=['Img_URL','Lot_No','Item_Name','URL','Description','AuctionDate','Auctioneer'])
            lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','Lot_No','Item_Name','URL','Description','AuctionDate','Auctioneer'])          
            datadf.to_csv(os.path.join(rawdataFloderpath,'industrial-auctions_'+keyword+'.csv'),index=False)
            datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
            if len(datadf)==0:
                driver.close()
            else:
                datadf[['Auction_Type','Location']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
                datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
                FinalInsertedCount=datadf
                FinalInsertedCountDF=datadf				
                datadf.to_csv(os.path.join(processeddataFloderpath,'industrial-auctions_'+keyword+'.csv'),index=False)
                driver.close()
    else:
        driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]         