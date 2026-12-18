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
def surplex(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):  
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get('https://www.surplex.com/en/')
    time.sleep(10)
    try:
        driver.find_element(By.CSS_SELECTOR,"button[class='btn btn--primary js-consentText js-acceptAllBtn']").click()    
    except:
        try:
            driver.find_element(By.XPATH,"//*[@id='consentModal']/div/div/div[3]/button[1]").click()
        except:
            driver.find_element(By.XPATH,"//button[contains(text(),'Accept and continue')]").click()        
    time.sleep(2)    
    driver.find_element(By.ID,"searchInput").send_keys(keyword)
    driver.find_element(By.ID,"searchButton").click()
    time.sleep(5)
    totalnoofitems=''    
    if driver.find_elements(By.XPATH,'//h5[contains(text(),"Unfortunately we have no suitable items for your search.")]'):
        totalnoofitems=0
    else:
        totalnoofitems=int(driver.find_element(By.CSS_SELECTOR,"span[class='count js-counter--digit catalogue__headerCount']").text.strip())
       
    print(totalnoofitems)
    if totalnoofitems==0:
        loops=0            
    else:
        loops=int(totalnoofitems/50)+1        
        time.sleep(10)
        time.sleep(10)        
        try:
            driver.find_element(By.CSS_SELECTOR,"div[class='cookieinfo-close']").click()
        except:
            pass
        try:
            driver.find_element(By.XPATH,"/html/body/w-div/w-div/w-div/span").click()
            #print("clicked")
        except:
            try:
                driver.find_element(By.XPATH,"//w-div/w-div/w-div/span").click()
                #print("clicked")
            except:			
                #print("not-clicked")		
                pass
    print(loops)            
    data=[]
    startingURL ='https://www.surplex.com/en/m/'
    for lo in range(loops):
        #actions = ActionChains(driver)
        #driver.find_element_by_css_selector('body').send_keys(Keys.PAGE_DOWN)
        time.sleep(1)	
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='col js-article-watch--item bidding-is-neutral']"):
            #actions.move_to_element(prod).perform()
            #print(prod.text)
            #time.sleep(5)
            Lot_No=prod.get_attribute('data-article-id')
            print("Lot_No:",Lot_No)
            try:
                Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h5[class='cardProduct__title']").text)+"\""
                print("Item_Name:",Item_Name)
            except:
                Item_Name='N/A'			
            Auction_Type='For Auction'
            midURL1=Item_Name.replace('"', "")            
            midURL=midURL1.replace(" ", "-")
            #print("midURl:",midURL)            
            #print("AuctionDate:",AuctionDate)
            Auctioneer='Surplex'
            AuctionDate=""
            auctionDateRaw=""           
            try:
                auctionDateRaw=prod.find_element(By.CSS_SELECTOR,"span[class='js-end-date cardProduct__countdown']").find_element(By.TAG_NAME,'b').text.split()[0].strip()
                AuctionDate = datetime.strptime(auctionDateRaw, '%d/%m/%y').strftime('%m/%d/%Y')
                print ("The date is", AuctionDate)                    
            except:
                AuctionDate='N/A' 
            
            try:
                Img_URL=prod.find_element(By.CSS_SELECTOR,"img[itemprop='image']").get_attribute('src')
                print("Img_URL1:",Img_URL)
            except:
                Img_URL='N/A'        
            
            Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"h5[class='cardProduct__title']").text)+"\""
            print("Description:",Description)           
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"div[class^='location location']").text
            except:
                Location='N/A'		
            try:
                URL=prod.find_element(By.CSS_SELECTOR,"h5[class='cardProduct__title']").find_element(By.TAG_NAME,'a').get_attribute('href')
                print(URL)				
            except:
                try:			
                    URL=startingURL+midURL+'-'+Lot_No+'.html'
                    print("URl:",url)
                except:
                    URL='N/A'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'                     
            data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"div[class='next btn btn--small btn--tertiary']").click()
            time.sleep(10)
        except:
            pass
            
    if loops==0:
        driver.close()
        pass
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])	
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:    
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'surplex_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 				