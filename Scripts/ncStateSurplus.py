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
from filterScripts import filterdataframe,removeSpecialChars
def ncStateSurplus(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window() 
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Description="\""+removeSpecialChars(driver.find_element_by_css_selector("div[class='panel-body description']").text)+"\""            
        except:
            Description='N/A'
        try:
            Location=driver.find_element_by_css_selector("div[class='panel-body description']").text.split('Location:')[1].split('.')[0]            
        except:
            Location='NC'        
        try:
            AuctionDate=driver.find_element_by_css_selector("td[class='awe-rt-startingDTTM']").text
        except:
            AuctionDate='N/A'              
        return pd.Series([Description,Location,AuctionDate])
    driver.get("https://www.ncstatesurplus.com/ncstatesurplusauction")
    time.sleep(10)
    driver.find_element_by_name("FullTextQuery").send_keys(keyword)
    time.sleep(2)	
    driver.find_element_by_xpath("//button[@type='submit']").click()
    time.sleep(7)    
    data = []
    loop=True
    while loop:
         if driver.find_elements_by_xpath("//h5[contains(text(), 'Sorry, there were no results for your search.')]"):
            pass
         else:
            noofprod1 = len(driver.find_element_by_xpath("//*[@class='col-xs-12 col-md-9']").find_elements_by_tag_name('section'))
            #print("noof prod1=", noofprod1)
            for prod in driver.find_element_by_xpath("//*[@class='col-xs-12 col-md-9']").find_elements_by_tag_name('section'): 
                #actions.move_to_element(prod).perform()
                Lot_No = prod.get_attribute('data-listingid')
                #print(Lot_No)
                try:
                    Img_URL = prod.find_element_by_css_selector("img[class='img-responsive']").get_attribute('src')
                    #print(Img_URL)   
                except:
                    Img_URL="No Photos Available"
                Auction_Type ='For Auction'
                Item_Name = "\""+removeSpecialChars(prod.find_element_by_css_selector("h1[class='title']").find_element_by_tag_name('a').text)+"\""
                #print(Item_Name)			
                URL = prod.find_element_by_css_selector("h1[class='title']").find_element_by_tag_name('a').get_attribute('href')
                #print(URL)
                Auctioneer = prod.find_element_by_css_selector("h2[class='subtitle']").find_element_by_tag_name('a').text
                #print(Auctioneer)

                data.append([Lot_No,Item_Name, Auction_Type, Auctioneer, URL, Img_URL])                
         try:
             driver.find_element_by_link_text('»').click()
             time.sleep(5)
         except:
             loop=False

    if len(data)==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No','Item_Name','Auction_Type', 'Auctioneer', 'URL', 'Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No','Item_Name','Auction_Type', 'Auctioneer', 'URL', 'Img_URL'])        
        datadf.to_csv(os.path.join(rawdataFloderpath,'ncstatesurplus_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:        
            datadf[['Description','Location','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'ncstatesurplus_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 


