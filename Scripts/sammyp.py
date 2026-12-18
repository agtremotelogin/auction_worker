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
def sammyp(keyword,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    def getdescription(URL):
        driver.get(URL)
        time.sleep(2)               
        try:
            Description=driver.find_element(By.XPATH,"//div[2]/div[2]/div").text
            print(Description)            
        except:
            Description='N/A' 
                
        try:
            Location=driver.find_elements(By.XPATH,"//div[@class='et_pb_text_inner']/strong[3]").text  
            print(Location)            
        except:
            Location='N/A' 
        try:
            AuctionDate=driver.find_elements(By.XPATH,"//div[@class='et_pb_text_inner']/strong[2]").text  
            print(AuctionDate)            
        except:
            AuctionDate='N/A'               
                
        return pd.Series([Location,Description,AuctionDate])	
    driver.get('https://sammyp.com/servlet/Search.do')
    time.sleep(5)
    driver.find_element(By.ID, "searchCatalog-keyword").send_keys(keyword, Keys.ENTER)
    time.sleep(5)
    loops = ''
    try:
        loops=int(driver.find_element(By.XPATH, "//p[@style='text-align: center;']//a[last()]").text.strip())  
        print(loops)            
    except:
        try:
            loops=int(driver.find_element(By.XPATH, "//div[2]/div[2]/div/div/p/span").text.strip())  
            print(loops)            
        except:
            loops = 0  
    
    print(type(loops))
    print(loops)            
    data=[]
    for lo in range(loops):
        #actions = ActionChains(driver)
        time.sleep(2)       
        for prod in driver.find_elements(By.CSS_SELECTOR, "div[class='et_pb_row et_pb_row_9 et_pb_gutters2 et_pb_row_1-4_1-2_1-4']"):
            #actions.move_to_element(prod).perform()        
            No=prod.find_element(By.XPATH, "//div[2]/div[1]/div/h2/a").text.strip()
            Lot_No = No[1:4]
            print(Lot_No)
            Item_Name="\""+removeSpecialChars(prod.find_element(By.XPATH, "//div[2]/div[1]/div/h2/a").text.strip())+"\""
            print(Item_Name)            
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"span[class='et_pb_image_wrap']").find_element(By.TAG_NAME, 'img').get_attribute('src')
                print(Img_URL)			
            except:
                Img_URL=''
            URL=prod.find_element(By.XPATH, "//div[2]/div[1]/div/h2/a").get_attribute('href')
            print(URL)            
            Auctioneer='sammyp'
            Auction_Type='For Auction'            
            data.append([Lot_No,Item_Name,Auction_Type,Auctioneer,Img_URL,URL])
        try:
            driver.find_element(By.LINK_TEXT,"Next 20 Items").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Auctioneer','Img_URL','URL'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Auction_Type','Auctioneer','Img_URL','URL'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'sammyp_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:		
            datadf[['Location','Description','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]
            FinalInsertedCount=datadf             
            datadf.to_csv(os.path.join(processeddataFloderpath,'sammyp_'+keyword+'.csv'),index=False)
            driver.close() 
    return [len(lengthOfDataFrame),len(FinalInsertedCount)] 