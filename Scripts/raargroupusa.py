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
def raargroupusa(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        try:
            Location=driver.find_elements(By.CSS_SELECTOR,"span[class='fs14 white']")[1].text
        except:
            Location='N/A'
        print(Location)
        try:
            AuctionDate=driver.find_element(By.CSS_SELECTOR,"p[class='price ttu mt6']").text
        except:
            AuctionDate ="For Sale"                
        return pd.Series([Location,AuctionDate])    
    
    driver.get("https://www.raargroupusa.com/")
    time.sleep(5) 
    try:	
        driver.find_element(By.CSS_SELECTOR,"div[class='showhide hand']").click()
        time.sleep(3)
        print("click")
    except:	
        pass		
    driver.find_element(By.ID,"inputString").send_keys(keyword)
    time.sleep(2)  			
    time.sleep(2)     
    driver.find_element(By.CSS_SELECTOR,"input[name='input']").click()
    time.sleep(5) 
    loops=""   	
    if driver.find_elements(By.XPATH,"//p[contains(text(), 'No record(s) Found !')]"):
        loops=0	
    else:
        data=[]
        loop=True
        while loop:            
            for prod in driver.find_elements(By.CSS_SELECTOR,"li[class='xitemContainer']"):
                try:
                    Img_URL = prod.find_element(By.CSS_SELECTOR,"img[class='img-responsive']").get_attribute('src')
                    print("img1",Img_URL)
                except:					
                    Img_URL = "N/A"
                Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='pro-head-1']").find_element(By.TAG_NAME,'a').text.strip())+"\""
                print(Item_Name)                		
                try:
                    Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"span[class='text-center fs13 weight400']").text.strip())+"\""
                except:				
                    Description = ""      
                print(Description)
                Auctioneer = "raargroupusa"
                Auction_Type ="For Sale"
                URL = prod.find_element(By.CSS_SELECTOR,"p[class='pro-head-1']").find_element(By.TAG_NAME,'a').get_attribute('href')
                print("URL1",URL)
                try:
                    Lot_No = prod.find_element(By.CSS_SELECTOR,"p[class='text-center']").find_element(By.TAG_NAME,'a').get_attribute('href').split('now/')[1].strip()
                    print("Lot_No1",Lot_No)
                except:				
                    Lot_No ="N/A" 
                print(Lot_No)
                try:
                    imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
                except:
                    imageName='Not available'			
                data.append([Lot_No, Item_Name, Description, Auction_Type, Auctioneer, URL, Img_URL,imageName])
            loop=False            
			
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name', 'Description', 'Auction_Type', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No', 'Item_Name', 'Description', 'Auction_Type', 'Auctioneer', 'URL', 'Img_URL','imageName'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'raargroupusa_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Location','AuctionDate']] = datadf[['URL']].apply(lambda x: GetDetailsOfItem(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf  
            FinalInsertedCountDF=datadf 			
            datadf.to_csv(os.path.join(processeddataFloderpath,'raargroupusa_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]    
    

    
    
    