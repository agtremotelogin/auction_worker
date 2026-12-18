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
def obenaufauctionsonlin(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    ##########################################################################
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)        

        try:
            Description=driver.find_element_by_css_selector("div[id='Description-tab-1']").text 
        except:
            Description = 'N/A' 
        #print(Description)
        driver.find_element_by_css_selector("h4[class='mt-3']").find_elements_by_tag_name("a")[1].click()
        time.sleep(2)			
        try:
            Location=driver.find_element_by_css_selector("div[class='px-3']").find_element_by_tag_name("span").text
        except:
            Location = 'N/A'   
        #print(Location)			
        return pd.Series([Location,Description])
    
    ##########################################################################
    driver.get("https://bid.obenaufauctionsonline.com/Public")
    time.sleep(10)
    driver.find_element_by_css_selector("input[id='txtSearch']").send_keys(keyword)
    try:
        driver.find_element_by_css_selector("span[class='input-group-addon iconSearch']").click()
    except:
        driver.find_element_by_css_selector("span[class='input-group-addon searchText iconSearch']").click()
    time.sleep(5)
    if driver.find_elements_by_xpath("//span[contains(text(), '  No Data Available')]"):
        totalNoOfItemsInPage=0
        loops=0
    else:
        totalNoOfItemsInPage=int(driver.find_element_by_css_selector("div[class='mb-3 mr-2 font-weight-600 show-enteries']").text.split('-')[1].split('of')[0].strip())
        itemsperpage=100
        print(totalNoOfItemsInPage)
        loops=int(totalNoOfItemsInPage/itemsperpage)+1           
    data=[]
    for loop in range(loops):
        for item in driver.find_elements_by_css_selector("div[class='bg-white border mt-2 px-1 py-3 d-flex  flex-wrap']"):
            Lot_No=item.find_element_by_css_selector("span[class='linkbuttons']").text
            URL=item.find_element_by_css_selector("h4[class='Itemlist-Lottitle mt-0']").find_element_by_tag_name('a').get_attribute('href')
            Img_URL=item.find_element_by_css_selector("a[class='carousel-item watchlist-item-inner active']").find_element_by_tag_name('img').get_attribute('src')
            Item_Name="\""+removeSpecialChars(item.find_element_by_css_selector("span[class='linkbuttons']").text)+"\""
            auctiondateRaw=item.find_elements_by_css_selector("span[class='mb-0 local-date-time']")[1].text
            date_time_str =  ' '.join(map(str,auctiondateRaw.split(' ')[2:5])).strip()
            imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)              
            try:			
                AuctionDate =datetime.strptime(date_time_str, '%B %d %Y').strftime('%m/%d/%Y')
            except:
                AuctionDate =datetime.strptime(date_time_str, '%b %d %Y').strftime('%m/%d/%Y')			
            #print("AuctionDate",AuctionDate)
            Auction_Type ='For Auction'
            Auctioneer = 'obenaufauctionsonline'
            data.append([Lot_No,URL,imageName,Img_URL,Item_Name,AuctionDate,Auction_Type,Auctioneer])            
        try:
            driver.find_element_by_link_text("Next").click()
            time.sleep(3)
        except:
            try:
                driver.find_element_by_link_text(">>").click()
                time.sleep(3)
            except:
                pass
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','URL','imageName','Img_URL','Item_Name','AuctionDate','Auction_Type','Auctioneer'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','URL','imageName','Img_URL','Item_Name','AuctionDate','Auction_Type','Auctioneer'])      
        datadf.to_csv(os.path.join(rawdataFloderpath,'obenaufauctionsonline_'+keyword+'.csv'),index=False)
        #datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Location','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'obenaufauctionsonline_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 