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
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
 
from filterScripts import filterdataframe,removeSpecialChars,saveImageInFolder
def BidSpoterUK(keyword,SiteName,negitivePostiveKeyword,lengthOfDataFrame,FinalInsertedCount,FinalInsertedCountDF):
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()   
    def getdescription(URL):
        driver.get(URL)
        WebDriverWait(driver, 45).until(expected_conditions.presence_of_element_located((By.CLASS_NAME, "header")))         
        time.sleep(2)
        
        try: 
            Description="\""+removeSpecialChars(driver.find_elements_by_css_selector("div[class='tinyMCEContent translate']")[1].text)+"\""
            #print("First",Description) 
        except:
            Description= ""            
        AuctionDateMain=""		
        try:
            auctiondateRow=driver.find_element_by_css_selector("div[id='timer']").find_element_by_tag_name('span').text
            date_time_str = ' '.join(map(str,auctiondateRow.split(' ')[0:3]))
            print(date_time_str)
            try:
                AuctionDateMain =datetime.strptime(date_time_str, '%b %d, %Y').strftime('%m/%d/%Y')
            except:	
                AuctionDateMain =datetime.strptime(date_time_str, '%B %d, %Y').strftime('%m/%d/%Y')			
        except:
            pass	
        try: 
            print(driver.find_element_by_css_selector("div[class='ui top attached tabular menu']").find_elements_by_tag_name("a")[1].text)		
            driver.find_element_by_css_selector("div[class='ui top attached tabular menu']").find_elements_by_tag_name("a")[1].click()
            time.sleep(1)
            if(driver.find_elements_by_xpath("//h5[contains(text(), 'Ends from')]")):
                date_time_str=driver.find_element_by_css_selector("div[class='item sale-date-lots']").find_element_by_tag_name('time').get_attribute('datetime').split('T')[0].strip()
            else:
                date_time_str=driver.find_element_by_css_selector("div[class='content datetime']").find_element_by_tag_name('time').get_attribute('datetime').split('T')[0].strip()
            #print("date_time_str",date_time_str) 
            AuctionDate =datetime.strptime(date_time_str, '%Y-%m-%d').strftime('%m/%d/%Y')
            #print("First",AuctionDate)
            			
        except:
            try:
                driver.find_element_by_css_selector("p[class='description']").find_element_by_tag_name("a").click()
                WebDriverWait(driver, 45).until(expected_conditions.presence_of_element_located((By.CLASS_NAME, "description")))
                date_time_str=driver.find_element_by_css_selector("span[class='auction-sale-dates']").find_element_by_tag_name('time').get_attribute('datetime').split('T')[0].strip()
                print("date_time_str1",date_time_str) 
                AuctionDate =datetime.strptime(date_time_str, '%Y-%m-%d').strftime('%m/%d/%Y')
                print("second",AuctionDate)	                	
            except:	
                AuctionDate= AuctionDateMain			
        return pd.Series([Description,AuctionDate])	       

    driver.get("https://www.bidspotter.co.uk/en-gb")
    time.sleep(10)	
    driver.find_element_by_id("main-search-term").send_keys(keyword)
    driver.find_element_by_id("main-search_btn").click()
    time.sleep(10)
    totalnoofproducts=int(driver.find_element_by_css_selector("pagination[class='pagination-top']").find_element_by_css_selector("ul[class='pageSize page-size']").find_elements_by_tag_name('li')[0].text.split()[0])    
    if(totalnoofproducts>0):
        loops=int(totalnoofproducts/60)+1
    else:
        loops=totalnoofproducts  
    #print(loops)totalNoOfItemsOnSite
    data=[]
    for lo in range(loops):
        actions = ActionChains(driver)
        time.sleep(5)
        for prod in driver.find_element_by_id("results").find_elements_by_css_selector("article[class^='panel item ']"):
            #print(prod.find_element_by_css_selector("div[class='lot-header']").find_element_by_tag_name("a").text)
            Img_URL=prod.find_element_by_tag_name("img").get_attribute('src')
            Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("span[class='lot-title']").text)+"\""
            if (Item_Name==''):
                Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='lot-header']").find_element_by_tag_name("a").text)+"\""
            else:
                pass
            #print(Item_Name)             
            URL=prod.find_element_by_css_selector("div[class='lot-header']").find_element_by_tag_name("a").get_attribute('href')
            Auctioneer=prod.find_element_by_css_selector("div[class='byline client-url']").text
            try:
                Location=prod.find_element_by_css_selector("span[class^='lotlocation']").text.split("Location:")[1].strip()
            except:
                try:
                    Location=prod.find_element_by_css_selector("span[class='lotlocation']").text.split("Location:")[1].strip()
                except:
                    Location='N/A'
            #Description="\""+removeSpecialChars(prod.find_element_by_css_selector("div[class='description']").find_element_by_tag_name("p").text)+"\""
            Auction_Type="For Auction"
            Lot_No=URL.split('lot-')[1]
            try:
                imageName=saveImageInFolder(Img_URL,SiteName,Lot_No)               
            except:
                imageName='Not available' 
            data.append([Item_Name,Location,Auction_Type,Auctioneer,URL,Img_URL,Lot_No,imageName])
        
        try:
            driver.find_element_by_css_selector("a[class='next']").click()
        except:
            try:
                if(lo<loopNoOfTime):
                    driver.get("https://www.bidspotter.co.uk/en-gb/search-results?searchTerm="+"+".join(keyword.split())+"&page="+str(lo+2))
                    time.sleep(5)
                else: 
                    pass               
            except:
                 pass 
            
    
    if loops==0:
        pass
        driver.close()
    else:
        datadf=pd.DataFrame(data,columns=['Item_Name','Location','Auction_Type','Auctioneer','URL','Img_URL','Lot_No','imageName'])
        lengthOfDataFrame=pd.DataFrame(data,columns=['Item_Name','Location','Auction_Type','Auctioneer','URL','Img_URL','Lot_No','imageName'])         
        datadf.to_csv(os.path.join(rawdataFloderpath,'bidSpotterUK_'+keyword+'.csv'),index=False)
        datadf=filterdataframe(datadf,['Item_Name'],keyword,negitivePostiveKeyword)
        if len(datadf)==0:
            driver.close()
        else:
            datadf[['Description','AuctionDate']] = datadf[['URL']].apply(lambda x: getdescription(x[0]) , axis=1)
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL','imageName']]
            FinalInsertedCount=datadf
            FinalInsertedCountDF=datadf			
            datadf.to_csv(os.path.join(processeddataFloderpath,'bidSpotterUK_'+keyword+'.csv'),index=False)
            driver.close()    
    return [len(lengthOfDataFrame),len(FinalInsertedCount),FinalInsertedCountDF]   

        
    