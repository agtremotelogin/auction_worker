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
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def yellowtagauctions(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()       
    driver.get("https://www.yellowtagauctions.com/auctions")
    time.sleep(7)
    driver.find_element(By.CSS_SELECTOR,"input[class='searchInput']").send_keys(keyword)
    time.sleep(2)
    driver.find_element(By.CSS_SELECTOR,"div[class='controls auctionlist-controls-top']").find_element(By.TAG_NAME,'button').click()
    time.sleep(7)
    try:
        driver.find_element(By.CSS_SELECTOR,"select[id='lotsPerPageSelect']").find_elements(By.TAG_NAME,'option')[5].click()
        time.sleep(7)
    except:	
        pass	
    loops = ""
    data=[]
    if driver.find_elements(By.XPATH,"//p[contains(text(), 'No Auctions Found')]"):
        totalNoOfItemsInPage=0
        loops=0
    else:        
        actions = ActionChains(driver)
        time.sleep(5)
        noofprod1 = len(driver.find_elements(By.CSS_SELECTOR,"div[class='auction']"))
        #print(noofprod1)
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='auction']"):
            actions.move_to_element(prod).perform()
            try:
                Img_URL = prod.find_element(By.CSS_SELECTOR,"div[class='track']").find_elements(By.TAG_NAME,'div')[0].get_attribute('style').split('//')[1].split('"')[0]
                #print("img1",Img_URL)
            except:				
                try:
                    Img_URL = prod.find_element(By.CSS_SELECTOR,"div[class='imgContainer']").find_element(By.TAG_NAME,'img').get_attribute('src')
                    #print("img2",Img_URL)
                except:		
                    Img_URL = "N/A"
            Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='auctionTitle']").text.strip())+"\""
            #print(Img_URL)
            try:
                Location = prod.find_element(By.CSS_SELECTOR,"div[class='auctionLocation']").text.split(':')[1].strip()
                #print(Location)
            except:                
                Location="N/A"
            Description=""
            try:
                Description = "\""+removeSpecialChars(prod.find_element(By.XPATH,"//div[2]/div[2]/p[2]").text.strip())+"\""
            except:
                Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='auctionTitle']").text.strip())+"\""            
            #print(Description)
            Auctioneer = "yellowtagauctions"
            AuctionDate=""
            try:
                AuctionDate =prod.find_element(By.CSS_SELECTOR,"div[class='end-time']").find_element(By.TAG_NAME,'time').text.split(' ')[0].strip()
            except:
                try:
                    AuctionDate =prod.find_element(By.CSS_SELECTOR,"div[class='start-time']").find_element(By.TAG_NAME,'time').text.split(' ')[0].strip()
                except:
                    AuctionDate='00/00/0000'                
            Auction_Type='For Auction'
            try:
                Lot_No =  prod.find_element(By.CSS_SELECTOR,"div[class='slide current']").find_element(By.TAG_NAME,'a').get_attribute('href').split('auctions/')[1].split('/')[0].split('-')[0].strip()
                #print("Lot_No1",Lot_No)
            except:				
                try:
                    Lot_No = prod.find_element(By.CSS_SELECTOR,"div[class='track']").find_element(By.TAG_NAME,'a').get_attribute('href').split('auctions/')[1].split('/')[0].strip()
                    #print("Lot_No2",Lot_No)
                except:		
                    try:
                        Lot_No =prod.find_element(By.CSS_SELECTOR,"div[class='imgContainer']").find_element(By.TAG_NAME,'img').get_attribute('src').split('image/')[1].split('/')[0].strip()
                        #print("Lot_No3",Lot_No)
                    except:		
                        Lot_No ="N/A"
            #print(AuctionDate)
            try:
                URL = prod.find_element(By.CSS_SELECTOR,"div[class='track']").find_element(By.TAG_NAME,'a').get_attribute('href')
                #print("URL1",URL)
            except:				
                try:
                    URL = prod.find_element(By.CSS_SELECTOR,"div[class='slide current']").find_element(By.TAG_NAME,'a').get_attribute('href')
                    #print("URL2",URL)
                except:		
                    try:
                        URL = prod.find_element(By.CSS_SELECTOR,"div[class='auctionImage hideSliderArrows']").find_elements(By.TAG_NAME,'a')[0].get_attribute('href')
                        #print("URL3",URL)
                    except:		
                        URL ="N/A"
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'	
            data.append([Lot_No, Item_Name, Description, Location, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"a[class='next']").click()
            time.sleep(5)
        except:
            pass
			
    if len(data)==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])		
        datadf.to_csv(os.path.join(rawdataFloderpath,'yellowtagauctions_'+keyword+'.csv'),index=False)        
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:   
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf 			
            datadf.to_csv(os.path.join(processeddataFloderpath,'yellowtagauctions_'+keyword+'.csv'),index=False)
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    