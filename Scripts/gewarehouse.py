import os
import time
import sys
#os.chdir(r'C:\DataExtraction\Allsurpluse')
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
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def gewarehouse(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()   
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Description="\""+removeSpecialChars(driver.find_element_by_css_selector("div[id='itemDescription']").text.split('Location:')[0].strip())+"\""
            print(Description)
        except:
            try:
                Description="\""+removeSpecialChars(driver.find_element_by_css_selector("div[id='itemDescription']").text.strip())+"\""
                print(Description)
            except:		
                Description="N/A"
        try:
            time.sleep(2)
            driver.find_element_by_css_selector("a[class='x-saleinfo-modal clickable']").click()
        except:
            pass	
        time.sleep(1)	
        try:
            Location= driver.find_element_by_css_selector("p[id='saleInfoAddress']").text.strip()
            print("Location",Location)
        except:
            Location=" "
        if(Location ==" "):
            try:
                Location=driver.find_element_by_css_selector("div[id='itemDescription']").text.split('Location:')[1].split(' ')[0].strip()
                print(Location)
            except:		
                Location="N/A"
        print("Location",Location)				
        return pd.Series([Description,Location])		
    driver.get("https://www.linkwarehouse.com/#!/search")
    time.sleep(10)
    '''try:
       time.sleep(5)
       #driver.find_element_by_css_selector("div[class='intercom-1j7qbrx e17pinjc7']").click()
       driver.find_element_by_xpath("//*[@id='intercom-container']/div/div/div/div/div/div[3]/svg").click()
    except:
        pass'''
    time.sleep(5)        
    driver.find_element_by_id("searchFilter").send_keys(keyword)
    time.sleep(3)     
    driver.find_element_by_id("search-submit").click()
    time.sleep(10)
    print(driver.find_element_by_id("currentNumberOfItems").text)
    totalNoOfItemsOnSite=int(driver.find_element_by_id("currentNumberOfItems").text)
    print(totalNoOfItemsOnSite)
    if totalNoOfItemsOnSite==0:
        loopNoOfTime=0
    else:
        loopNoOfTime=int(totalNoOfItemsOnSite/20)+1
    data=[]
    for lo in range(loopNoOfTime):
        actions = ActionChains(driver)
        time.sleep(5)    
        for prod in driver.find_elements_by_css_selector("div[class='grid-item grid-container--item thumbnail timedItemundefined']"):
            actions.move_to_element(prod).perform() 
            time.sleep(1)            
            print("status",prod.find_element_by_css_selector("strong[id^='timeLeft']").text)
            if (prod.find_element_by_css_selector("strong[id^='timeLeft']").text=="Bidding on this item has ended"):
                pass
            else:            
                try:
                    try:
                        Img_URL=prod.find_element_by_css_selector("img[class='list-item--thumbnail img-responsive']").get_attribute('src')
                        print(Img_URL)
                    except:  
                        try:
                            Img_URL=prod.find_element_by_css_selector("img[class='grid-item--thumbnail']").get_attribute('src')
                            print(Img_URL) 
                        except: 
                            Img_URL="N/A"                        
                    Lot_No=prod.find_element_by_css_selector("div[class='label label-primary']").text.strip()
                    print(Lot_No)				
                    AuctionDate=prod.find_element_by_css_selector("strong[id^='timeLeft']").text
                    print(AuctionDate)				
                    Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("a[id^='itemsDetailsTitleLink']").text)+"\""
                    print(Item_Name)
                    URL=prod.find_element_by_css_selector("a[id^='itemsDetailsTitleLink']").get_attribute('href')
                    print(URL)	
                    imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)                    
                    Auction_Type="For Auction"
                    Auctioneer="Linkwarehouse"
                    data.append([Lot_No,Item_Name,imageName,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
                except:
                    pass			
        try:
            driver.find_element_by_css_selector("a[aria-label='Next']").click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0 or len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','imageName','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','imageName','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'gewarehouse_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Description','Location']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf      
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'gewarehouse_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]             
