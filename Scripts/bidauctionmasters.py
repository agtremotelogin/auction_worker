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
from datetime import date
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
def bidauctionmasters(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    ##########################################################################
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_element_by_css_selector("a[id='bw_location']").text
        except: 
            Location="N/A" 
        return pd.Series([Location])
    
    ##########################################################################
    driver.get("https://www.auctionmasters.com/")
    time.sleep(10)
    driver.find_element_by_css_selector("input[name='keywords']").send_keys(keyword)
    time.sleep(2)	
    driver.find_element_by_css_selector("button[id='inventory-search-btn']").click()
    time.sleep(5)
    loops=""
    if driver.find_elements_by_xpath("//p[contains(text(), 'Please check your spelling or try a different search term or phrase.')]"):
        totalNoOfItemsInPage=0
        loops=0
    else:
        data=[]
        nextPage=2
        loop=True
        while loop:
            noofprod1 = len(driver.find_elements_by_css_selector("div[class='col-lg-4 col-md-6 col-sm-6 col-xs-12']"))
            print(noofprod1)
            for prod in driver.find_elements_by_css_selector("div[class='col-lg-4 col-md-6 col-sm-6 col-xs-12']"):
                try:
                    Img_URL = prod.find_element_by_css_selector("img[class='lazyOwl img-responsive ls-is-cached lazyloaded']").get_attribute('src')
                    print("img1",Img_URL)
                except:					
                    Img_URL = "N/A"
                Item_Name = "\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='col-md-12 col-sm-12 col-xs-12']").find_element_by_tag_name('h2').find_element_by_tag_name('a').text.strip())+"\""
                print(Item_Name)
                AuctionDateText=""
                try:
                    AuctionDateText = prod.find_element_by_css_selector("UL[class='list-unstyled']").find_element_by_tag_name('strong').text.strip().split('@')[0].strip()
                except:
                    AuctionDateText = prod.find_element_by_css_selector("UL[class='list-unstyled']").find_elements_by_tag_name('li')[1].text.strip().split('@')[0].strip()
                print(AuctionDateText)
                dt=date.today()
                auctionDateRaw=str(AuctionDateText) +' '+str(dt.year)
                AuctionDate =""
                try:
                    AuctionDate = datetime.strptime(auctionDateRaw, '%B %d %Y').strftime('%m/%d/%Y')
                except:
                    AuctionDate = datetime.strptime(auctionDateRaw, '%b %d %Y').strftime('%m/%d/%Y')
                print ("The date is", AuctionDate)
                #Location = prod.find_element_by_css_selector("div[class='auctionLocation']").text.strip()
                #print(Location)			
                try:
                    Description = "\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='margin-bottom-10']").text.strip())+"\""
                except:				
                    Description = ""      
                print(Description)
                Auctioneer = "bidauctionmasters"
                Auction_Type ="For Auction"
                URL = prod.find_element_by_css_selector("div[class='col-md-12 col-sm-12 col-xs-12']").find_element_by_tag_name('h2').find_element_by_tag_name('a').get_attribute('href')
                print("URL1",URL)
                try:
                    Lot_No =  URL.split('item=')[1].strip()
                    #print("Lot_No1",Lot_No)
                except:				
                    Lot_No ="N/A" 
                print(Lot_No)				
                data.append([Lot_No, Item_Name, Description, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL])
                nextLink="Page "+str(nextPage)
                #print(nextLink)
            try:
                driver.find_element_by_css_selector("a[title='"+str(nextLink)+"']").click()
                time.sleep(5)
                nextPage=nextPage+1
                print(nextPage)
            except:
                loop=False
                pass                
			
    if loops==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])		
        datadf.to_csv(os.path.join(rawdataFloderpath,'bidauctionmasters_'+keyword+'.csv'),index=False)        
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:   
            datadf[['Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf       
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'bidauctionmasters_'+keyword+'.csv'),index=False)
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
