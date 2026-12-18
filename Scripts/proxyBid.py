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
def proxyBid(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        try:
            WebDriverWait(driver, 59).until(expected_conditions.presence_of_element_located((By.ID, "ViewLotInCatalog"))) 
        except:
            time.sleep(10)        
        if driver.find_elements(By.XPATH,"//h1[contains(text(), 'Content Unavailable')]"):
            pass
        else:
            Img_URL=''
            try:
                Lot_No=driver.find_element(By.ID,"lotNumber").text.split("#")[1].strip()
            except:
                Lot_No='N/A'
            try:
                Auctioneer="\""+removeSpecialChars(driver.find_element(By.ID,"auctionCompanyTitle").text)+"\""
            except:
                Auctioneer='N/A'
            try:
                Location=driver.find_element(By.ID,"locationLink").text
            except:
                Location='N/A'
            try:
                Description="\""+removeSpecialChars(driver.find_element(By.ID,"lotDescription").text)+"\""
            except:
                Description='N/A'
            try:
                Img_URLLink=driver.find_element(By.CSS_SELECTOR,"div[class='image-gallery-image']").find_element(By.TAG_NAME,'img').get_attribute('src')
                Img_URLCount=Img_URLLink.find("jpg")
                if(Img_URLCount>0):
                    Img_URL=Img_URLLink
            except:
                Img_URL='N/A' 
            actions = ActionChains(driver)        
            try:
                print(driver.find_element(By.CSS_SELECTOR,"div[class^='breadCrumb responsive-width']").find_element(By.TAG_NAME,'span').find_elements(By.TAG_NAME,'a')[1].text)
                driver.find_element(By.CSS_SELECTOR,"div[class^='breadCrumb responsive-width']").find_element(By.TAG_NAME,'span').find_elements(By.TAG_NAME,'a')[1].click()
            except:
                driver.find_element(By.CSS_SELECTOR,"a[id='ViewLotInCatalog']").click()	
                product=driver.find_element(By.CSS_SELECTOR,"div[id='auctionInfoBlock']")
                actions.move_to_element(product).perform()   
                WebDriverWait(driver, 45).until(expected_conditions.presence_of_element_located((By.ID, "auctionInfoBlock")))            
            AuctionDate =""
            try:
                WebDriverWait(driver, 59).until(expected_conditions.presence_of_element_located((By.CLASS_NAME, "catalogDate")))
                try:
                    auctiondateRaw=driver.find_elements(By.CSS_SELECTOR,"span[class^='catalogDate']")[1].text.split('|')[0].split(',')[1:]
                    print("auctiondateRaw1",auctiondateRaw)
                except:
                    driver.get(URL)
                    WebDriverWait(driver, 59).until(expected_conditions.presence_of_element_located((By.ID, "ViewLotInCatalog")))
                    driver.find_element(By.CSS_SELECTOR,"a[id='ViewLotInCatalog']").click()	
                    time.sleep(2)
                    actions.move_to_element(driver.find_elements(By.CSS_SELECTOR,"span[class^='catalogDate']"))[1].perform()   
                    time.sleep(2)
                    auctiondateRaw=driver.find_elements(By.CSS_SELECTOR,"span[class^='catalogDate']")[1].text.split('|')[0].split(',')[1:]            
                    print("auctiondateRaw2",auctiondateRaw)
                date_time_str =  ' '.join(map(str,auctiondateRaw)).strip()
                print("date_time_str",date_time_str)            
                try:			
                    AuctionDate =datetime.strptime(date_time_str, '%B %d %Y').strftime('%m/%d/%Y')
                except:
                    AuctionDate =datetime.strptime(date_time_str, '%b %d %Y').strftime('%m/%d/%Y')			
                print("AuctionDate",AuctionDate)
            except:
                pass
        			
            return pd.Series([Lot_No,Auctioneer,Location,Description,Img_URL,AuctionDate])
   
    driver.get("https://www.proxibid.com/asp/SearchAdvanced_i.asp?searchTerm="+"+".join(keyword.split()))
    time.sleep(10)
    print(keyword)
    #driver.find_elements_by_css_selector("input[id='search-input']")[2].send_keys(keyword)
    #driver.find_elements(By.CSS_SELECTOR,"input[placeholder='Search items, auction events, or auction houses']")[2].send_keys(keyword)   
    #driver.find_element(By.CSS_SELECTOR,"header[class='sc-fTFjTM bhtsAY']").find_element(By.CSS_SELECTOR,"div[class='sc-jaXxmE fXbxYo']").find_element(By.XPATH,"//*[@id='search-input']").send_keys(keyword)
    time.sleep(2)
    print("keyword")
    #driver.find_element(By.CSS_SELECTOR,"div[class='sc-jaXxmE fXbxYo']").find_element(By.CSS_SELECTOR,"div[class='sc-dCFHLb eytEEX']").find_element(By.CSS_SELECTOR,"button[id='search-input-button']").click()
    time.sleep(10) 
    time.sleep(10)    
    WebDriverWait(driver, 45).until(expected_conditions.presence_of_element_located((By.ID, "resultCount"))) 
    try:    
        driver.find_element(By.CSS_SELECTOR,"button[data-description='cookieAccept']").click()
    except:
        pass
    totalNoOfItemsOnSite=0  
        
    try:    
        totalNoOfItemsOnSite=int(driver.find_element(By.ID,"lot").find_element(By.TAG_NAME,'span').text.split('(')[1].split(')')[0].replace(",",''))
    except:  
        try:
            totalNoOfItemsOnSite=int(driver.find_element(By.ID,"lot").find_element(By.TAG_NAME,'span').text.split('(')[1].split(')')[0])
        except:
            try:
                totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[class='searchAdv_summary_right_bottom']").text.split()[0].replace(",",''))
            except:
                totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[class='searchAdv_summary_right_bottom']").text.split()[0])            
    print(totalNoOfItemsOnSite)
    if totalNoOfItemsOnSite==0:
        loopNoOfTime=0
    else:
        loopNoOfTime=int(totalNoOfItemsOnSite/25)+1
    data=[]
    for lo in range(loopNoOfTime):
        time.sleep(10) 
        for prod in driver.find_element(By.CSS_SELECTOR,"div[id='search_results_div']").find_elements(By.CSS_SELECTOR,"div[class='cell xsmall-6 small-6 medium-4 gallery-card']"):
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='lotTitle']").text)+"\""
            Auction_Type='For Auction'
            URL=prod.find_element(By.TAG_NAME,"a").get_attribute('href')
            data.append([Item_Name,Auction_Type,URL])
        try:
            driver.find_element(By.CSS_SELECTOR,"li[id='nextPageLink']").click()
            time.sleep(10)
            time.sleep(5) 
            time.sleep(10)            
        except:
            pass     
    if len(data)==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Auction_Type','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Auction_Type','URL'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'proxybid_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Lot_No','Auctioneer','Location','Description','Img_URL','AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'proxybid_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]  