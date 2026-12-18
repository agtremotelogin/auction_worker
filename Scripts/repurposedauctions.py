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
from filterScripts import filterdataframe,removeSpecialChars
def repurposedauctions(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    ##########################################################################
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)        
        driver.find_element_by_xpath("//*[@id='TableTop']/tbody/tr/td[2]/a").click()
        time.sleep(1)
        try:
            AuctionDate=driver.find_element_by_xpath("//*[@id='Content']/table/tbody/tr[2]/td[2]").find_element_by_tag_name("p2").text
        except:
            AuctionDate ='N/A'
        try:    
            Location=driver.find_element_by_css_selector("//*[@id='Content']/table/tbody/tr[3]/td[2]/b/font").text.split('\n')[1]
        except:
            Location = 'N/A'
        return pd.Series([AuctionDate,Location])    
    ##########################################################################
    driver.get("http://www.repurposedauctions.net/")
    time.sleep(5)
    driver.find_element_by_css_selector("input[name='keyword']").send_keys(keyword)
    driver.find_element_by_css_selector("input[name='search']").click()
    time.sleep(5)
    if driver.find_elements_by_xpath("//p[contains(text(), 'No data found.  Try another search.')]"):
        totalNoOfItemsInPage=0
        loops=0
    else:
        totalNoOfItemsInPage=int(driver.find_element_by_xpath("//*[@id='TableTop']/tbody/tr/td[1]").text.split('(')[1].split()[0])
        itemsperpage=50
        loops=int(totalNoOfItemsInPage/itemsperpage)+1            
    data=[]
    for loop in range(loops):
        for item in driver.find_element_by_id("DataTable").find_element_by_tag_name('tbody').find_elements_by_css_selector("tr[valign='top']"):
            Lot_No=item.find_elements_by_tag_name('td')[0].find_element_by_tag_name('a').text
            #print(Lot_No)
            URL=item.find_elements_by_tag_name('td')[0].find_element_by_tag_name('a').get_attribute('href')
            #print(URL)
            Img_URL=item.find_elements_by_tag_name('td')[1].find_element_by_tag_name('img').get_attribute('src')
            #print(Img_URL)
            Item_Name="\""+removeSpecialChars(item.find_elements_by_tag_name('td')[2].text)+"\""
            #print(Item_Name)
            Description="\""+removeSpecialChars(item.find_elements_by_tag_name('td')[2].text)+"\""
            #print(Description)
            Auction_Type = 'For Auction'
            Auctioneer = 'repurposedauctions'
            data.append([Lot_No,URL,Img_URL,Item_Name,Description,Auction_Type,Auctioneer])
            
        try:
            driver.find_element_by_link_text("Next page").click()
            time.sleep(3)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Description','Auction_Type','Auctioneer'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','Img_URL','Item_Name','Description','Auction_Type','Auctioneer'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'repurposedauctions_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword )
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['AuctionDate','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'repurposedauctions_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 