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
def varnerequipment(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_element(By.CSS_SELECTOR,"li[class='liUnit LiInvLocation']").find_element(By.TAG_NAME,'span').text.strip()
        except:
            try:
                Location=driver.find_element(By.XPATH,"//label[contains(text(), 'Location:')]").find_element(By.XPATH,'..').text.strip()
            except:
                Location='N/A'
        print(Location) 
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"span[class='spnUnitValue  SalePrice']").text.strip()
        except:
            try:
                AuctionDate=driver.find_element(By.XPATH,"//label[contains(text(), 'Sale Price')]").find_element(By.XPATH,'..').text
            except:
                AuctionDate ="For Sale" 
        try:
            Description=driver.find_element(By.CSS_SELECTOR,"div[id='dvDetailsInfo']").text.strip()
        except:
            Description =""				
        return pd.Series([Location,AuctionDate,Description])    
    
    driver.get("https://www.varnerequipment.com/default.asp?page=xAllInventory")
    time.sleep(10)  
    driver.find_element(By.CSS_SELECTOR,"input[id='iSearch']").send_keys(keyword) 
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"button[id='iGoSearch']").click() 
    time.sleep(10)       
    if driver.find_elements(By.XPATH,"//div[contains(text(), 'Currently, there are no units in stock for your request.')]"):
        loopNoOfTime=0	
    else:  
        totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"span[class='Units']").text.split('(')[1].split(' ')[0].strip())
        loopNoOfTime=int(totalNoOfItemsOnSite/15)+1         
    data=[]
    for lo in range(loopNoOfTime):
        time.sleep(2)	
        for prod in driver.find_element(By.CSS_SELECTOR,"div[id='VehBody']").find_elements(By.TAG_NAME,'div'):
            Item_Name="\""+removeSpecialChars(prod.find_element(By.XPATH,"//div[@class='unitTitle']//a").text)+"\""
            print(Item_Name)
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='unitImg thumbImage']").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL="N/A"                
            URL=prod.find_element(By.XPATH,"//div[@class='unitTitle']//a").get_attribute('href')
            print(URL)
            Auctioneer='varnerequipment'
            Auction_Type = 'For Sale'
            try:
                Lot_No = prod.get_attribute('rel')
                print("Lot_No1",Lot_No)
            except:				
                try:
                    Lot_No = driver.find_element(By.CSS_SELECTOR,"span[class='unitValue']").text.strip()
                    print("Lot_No1",Lot_No)
                except:				
                    Lot_No ="" 
            print(Lot_No)
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'		
            data.append([Lot_No,Item_Name,Auctioneer,Auction_Type,Img_URL,URL,imageName])
        try:
            if((lo+2)<loopNoOfTime):
                driver.find_element(By.CSS_SELECTOR,"button[id='next']").click()
                time.sleep(10)
        except:
            pass
            
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auctioneer','Auction_Type','Img_URL','URL','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'varnerequipment_'+keyword+'.csv'),index=False)	
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','AuctionDate','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf       
            datadf.to_csv(os.path.join(processeddataFloderpath,'varnerequipment_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]  
    
