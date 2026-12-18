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
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars
def taysauctions(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)               
        try:
            Description=driver.find_element(By.CSS_SELECTOR,"div[id='description']").text
            print(Description)            
        except:
            Description='N/A' 
        driver.find_element(By.LINK_TEXT,'Locations').click()
        time.sleep(5)        
        try:
            Location=driver.find_elements(By.XPATH,"//div[@id='locations']/div[2]/div/a")[1].text  
            print(Location)            
        except:
            try:
                Location=driver.find_elements(By.XPATH,"//div[@id='dvmap-1']/div/a")[1].text  
                print(Location)            
            except:
                Location='N/A'             
                
        return pd.Series([Location,Description])	
    driver.get('https://www.taysauctions.com/items/page/1')
    time.sleep(15)
    loops=int(driver.find_element(By.XPATH, "//fieldset[1]/div[1]").text.split('of ')[1].strip())
    print(type(loops))
    print(loops)            
    data=[]
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(2)       
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[data-has_bid='0']"):
            actions.move_to_element(prod).perform()        
            Lot_No=prod.find_element(By.CSS_SELECTOR, "sup").find_element(By.TAG_NAME,'span').text
            print(Lot_No)
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"b[itemprop='name']").text)+"\""
            print(Item_Name)            
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='a']").get_attribute('src')
                print(Img_URL)			
            except:
                Img_URL=''
            URL=prod.find_element(By.CSS_SELECTOR,"a[class='item_title']").get_attribute('href')
            print(URL)
            try:
                AuctionDate=prod.find_element(By.CSS_SELECTOR,"li[class='timerem']").text 
                print(AuctionDate)            
            except:
                AuctionDate='N/A' 
            Auctioneer='Tays Realty & Auction'
            Auction_Type='For Auction'            
            data.append([Lot_No,Item_Name,Auction_Type,Auctioneer,AuctionDate,Img_URL,URL])
        try:
            driver.find_element(By.NEXT_PAGE,"Next Page").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Auctioneer','AuctionDate','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Auctioneer','AuctionDate','Img_URL','URL'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'taysauctions_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','Description']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'taysauctions_'+keyword+'.csv'),index=False)
            driver.close() 
    return [len(lengthOfDataFrame),len(FinalInsertedCount)] 