import os
import time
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
def orbitBid(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()
    def GetDetailsOfItem(URL):
        driver.get(URL)
        time.sleep(2)
        WebDriverWait(driver, 30).until(expected_conditions.presence_of_element_located((By.ID, "main")))
        return "\""+removeSpecialChars(driver.find_element(By.CSS_SELECTOR,"div[class='row item-attributes item-extra-info']").text)+"\""
    driver.get("https://bid.orbitbid.com/auctions")
    time.sleep(10)
    try:
        driver.find_element(By.XPATH,"""/html/body/div[4]/div/div/div[1]/h1/i""").click()
    except:
        pass
    driver.find_element(By.CSS_SELECTOR,"input[name='lot_keywords']").send_keys(keyword)
    time.sleep(1)
    driver.find_element(By.CSS_SELECTOR,'body').send_keys(Keys.PAGE_DOWN)
    time.sleep(1)
    try:
        driver.find_element(By.CSS_SELECTOR,"button[class='btn btn-block btn-primary']").click()
        time.sleep(5)
    except:
        pass     
    try:
        totalNoOfItemsOnSite=int(driver.find_element(By.CSS_SELECTOR,"div[class='listing-nav']").text.split("of")[1].split()[0])
    except:
        totalNoOfItemsOnSite=0
    if totalNoOfItemsOnSite==0:
        loopNoOfTime=0
    else:
        loopNoOfTime=int(totalNoOfItemsOnSite/30)+1
    data=[]
    for lo in range(loopNoOfTime):
        actions = ActionChains(driver)
        time.sleep(5)
        for prod in driver.find_elements(By.CSS_SELECTOR,"div[class^='item item-lot item-lot-']"):
            actions.move_to_element(prod).perform()
            Lot_No=prod.find_element(By.CSS_SELECTOR,"p[class='item-lot-number']").text
            URL=prod.find_element(By.CSS_SELECTOR,"p[class='item-lot-number']").find_element(By.TAG_NAME,'a').get_attribute('href')
            Item_Name="\""+removeSpecialChars(prod.find_element(By.CSS_SELECTOR,"p[class='item-title']").text)+"\""
            try:
                Location=prod.find_element(By.CSS_SELECTOR,"a[class='btn-location']").text
            except:
                Location=''
            AuctionDate=prod.find_element(By.CSS_SELECTOR,"li[class='item-end-time']").text.split()[3]
            Img_URL=prod.find_element(By.CSS_SELECTOR,"p[class='item-image']").find_element(By.TAG_NAME,'img').get_attribute('src')
            Auctioneer="Orbitbid"
            Auction_Type='For Auction'
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available'
            data.append([Lot_No,Item_Name,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL,imageName])
        try:
            driver.find_element(By.CSS_SELECTOR,"i[class='far fa-angle-right']").click()
        except:
            pass
    if loopNoOfTime==0:
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Lot_No','Item_Name','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Lot_No','Item_Name','Location','Auction_Type','AuctionDate','Auctioneer','URL','Img_URL','imageName'])       
        datadf.to_csv(os.path.join(rawdataFloderpath,'Orbitbid_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf['Description'] = datadf.apply(lambda row:GetDetailsOfItem(row['URL']) , axis = 1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf 
            FinalInsertedCountDF=datadf           
            datadf.to_csv(os.path.join(processeddataFloderpath,'Orbitbid_'+keyword+'.csv'),index=False)
            driver.close()
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF] 
    