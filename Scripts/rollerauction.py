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
def rollerauction(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    driver.get("https://www.rollerauction.com/auctions")
    time.sleep(7)
    driver.find_element(By.CSS_SELECTOR,"input[class='searchInput']").send_keys(keyword)
    time.sleep(2)
    driver.find_element(By.CSS_SELECTOR,"div[class='auctionListTopControls']").find_element(By.TAG_NAME,'button').click()
    time.sleep(7)
    try:
        driver.find_element(By.CSS_SELECTOR,"svg[class^='svg-inline--fa fa-list-ul fa-w-16 ']").click()
        time.sleep(3)
    except:
        pass
    loops = ""
    if driver.find_elements(By.XPATH,"//p[contains(text(), 'No Auctions Found')]"):
        totalNoOfItemsInPage=0
        loops=0
    else:
        data=[]
        actions = ActionChains(driver)
        time.sleep(5)
        noofprod1 = len(driver.find_elements(By.XPATH,"//div[@class='pagination']//span[last()]"))[0].text
        print(noofprod1)
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class='rol-auctionTile  hideSliderArrows']"):
            actions.move_to_element(prod).perform()
            try:
                Img_URL = prod.find_element(By.CSS_SELECTOR,"div[class='image']").find_element(By.TAG_NAME,'img').get_attribute('src')
                print("img1",Img_URL)
            except:				
                Img_URL = "N/A"
            Item_Name = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='title']").text.strip())+"\""
            #print(Item_Name)
            AuctionDate = prod.find_element(By.CSS_SELECTOR,"div[class='end-time']").find_element(By.TAG_NAME,'time').text.strip()
            #print(AuctionDate)
            Location = prod.find_element(By.CSS_SELECTOR,"div[class='location']").text.strip()
            #print(Location)			
            Description = "\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"div[class='description']").text.strip())+"\""
            #print(Description)
            Auctioneer = "rollerauction"
            Auction_Type ="For Auction"            
            URL = prod.find_element(By.CSS_SELECTOR,"div[class='image']").find_element(By.TAG_NAME,'a').get_attribute('href')
            Lot_No=URL.split('auctions/')[1][0:5]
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
    if loops==0:
        driver.close()
    else:
        datadf = pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data, columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName'])  
        datadf=filterdataframe(datadf,['Item_Name','Description'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else: 
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf        
            datadf.to_csv(os.path.join(processeddataFloderpath,'rollerauction_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]