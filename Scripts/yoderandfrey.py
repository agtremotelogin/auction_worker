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
def yoderandfrey(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    
    driver.get("https://yoderandfrey.com/en/equipment-search")
    time.sleep(10)
    driver.find_element(By.CSS_SELECTOR,"input[id='SearchTerm']").send_keys(keyword) 
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,"button[type='submit']").click() 
    time.sleep(10)   
    try:
        driver.find_element(By.XPATH,"//button[@class='button btn-success']/span").click()              
    except:
        pass
               
    loopNoOfTime=int(driver.find_element(By.XPATH,"//div[@class='small-6 large-6 show-for-medium cell']//ul[1]/li[last()-1]").text)
    print(loopNoOfTime)    
    data=[]
    for lo in range(loopNoOfTime):        
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='equipment-item ng-scope']"):
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"div[class='equipment-item-image']").find_element(By.TAG_NAME,"img").get_attribute('src')
                print(Img_URL)
            except:
                Img_URL = "https://images.yoderandfreylive.com/NoImage.jpg"            
            
            URL=prod.find_element(By.CSS_SELECTOR,"div[class='equipment-item-text']").find_element(By.TAG_NAME,"h2").find_element(By.TAG_NAME,"a").get_attribute('href')
            print(URL)                
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='equipment-item-text']").find_element(By.TAG_NAME,"h2").find_element(By.TAG_NAME,"a").text)+"\""
            print(Item_Name)
            try:
                Description ="\""+removeSpecialChars(prod.find_element(By.XPATH,"div[class='equipment-item-text']").find_element(By.TAG_NAME,"p").text)+"\""
                print(Description)
            except:
                Description = ""            
            Auction_Type="For Auction"
            Auctioneer='yoderandfrey'            
            Location = prod.find_element(By.XPATH,"//div[@class='equipment-item-footer']/p[1]").text
            print(Location)
            Lot_No=URL.split('=')[1]
            print(Lot_No)
            AuctionDate = prod.find_element(By.XPATH,"//div[@class='equipment-item-footer']/p[1]/span").text
            print(AuctionDate)
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Img_URL,URL,Item_Name,Auction_Type,Location,Lot_No,AuctionDate,Auctioneer,Description,imageName])
        try:
            driver.find_element(By.XPATH,"//div[@class='small-6 large-6 show-for-medium cell']//ul[1]/li[last()]/a").click()
            time.sleep(5)
        except:
            pass        
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Location','Lot_No','AuctionDate','Auctioneer','Description','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Img_URL','URL','Item_Name','Auction_Type','Location','Lot_No','AuctionDate','Auctioneer','Description','imageName'])
        datadf.to_csv(os.path.join(rawdataFloderpath,'yoderandfrey_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:            
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf          
            datadf.to_csv(os.path.join(processeddataFloderpath,'yoderandfrey_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]  
    