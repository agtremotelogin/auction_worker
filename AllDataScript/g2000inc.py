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
from filterScripts import filterdataframe,removeSpecialChars,uniqueLotNo
def g2000inc(lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window() 
    
    driver.get('https://g2000inc.com/buy/')
    time.sleep(10)
    try:
        driver.find_element(By.CSS_SELECTOR,"img[class='ctct-X']").click()
    except:
        pass    
    try:
        loops=int(driver.find_element(By.XPATH, "//ul[@class='pagination justify-content-center flex-wrap']/li[last()-1]/a").text.strip())                    
    except:
        loops = 0  
    print(loops)            
    data=[]
    for lo in range(loops):        
        time.sleep(2)       
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='card-body row']"):                   
            Lot_No=prod.find_element(By.CSS_SELECTOR, "p[class='mb-4']").text.split()[2]            
            print(Lot_No)
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR, "h3[class='mb-4 font-weight-bold']").text.strip())+"\""
            print(Item_Name)            
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[class='featurette-image img-fluid']").get_attribute('src')
                print(Img_URL)			
            except:
                Img_URL=''
            URL=uniqueLotNo(prod.find_element(By.CSS_SELECTOR, "a[class='btn btn-outline-secondary rounded-0 d-block']").get_attribute('href'))
            print(URL)            
            Auctioneer='g2000inc'
            Auction_Type='For Sale'
            Description = ''
            Location = ''
            AuctionDate=''
            if URL !='Available':            
                data.append([Lot_No,Item_Name,Auction_Type,Auctioneer,Img_URL,URL,Description,Location,AuctionDate])
            else:
                pass            
        try:
            driver.find_element(By.XPATH, "//ul[@class='pagination justify-content-center flex-wrap']/li[last()]/a").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Auctioneer','Img_URL','URL','Description','Location','AuctionDate'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Auctioneer','Img_URL','URL','Description','Location','AuctionDate'])        
        if len(datadf)==0:
            driver.close()
        else:		
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            FinalInsertedCountDF =datadf           
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 