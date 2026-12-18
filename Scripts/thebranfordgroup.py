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
import csv
from csv import writer
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars 
def thebranfordgroup(keyword,siteLinkURL,lengthOfDataFrame,FinalInsertedCountDF):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()	
    driver.get(siteLinkURL)
    time.sleep(10)
    time.sleep(10)	
    totalnoofproducts = 0
    data=[]
    readFiles=os.path.join(processeddataFloderpath,'thebranfordgroup'+'_'+keyword+'.csv')
    #print(readFiles)
    loops=True
    time.sleep(2)
    linkCatalog=""
    bidNow=""	
    lengthOfDataFrame=""
    FinalInsertedCountDF=""
    try:
        linkCatalog=driver.find_element_by_css_selector("a[id='dnn_ctr685_SaleDetailsWrapper_ctl00_linkCatalog']").text.strip()
    except:	
        try:		
            bidNow=driver.find_element_by_css_selector("a[id='dnn_ctr685_SaleDetailsWrapper_ctl00_linkBidNow']").text.strip()
        except:
            linkCatalog=""
            bidNow=""		
    if (linkCatalog=='Lot Catalog') or (bidNow=='Bid Now'):
        try:
            driver.find_element_by_id("dnn_ctr685_SaleDetailsWrapper_ctl00_linkCatalog").click()	
            time.sleep(10)	
            #print("linkCataloglik")
        except:	
            try:
                driver.find_element_by_id("dnn_ctr685_SaleDetailsWrapper_ctl00_linkBidNow").click()
                time.sleep(10)
                #print("bidNowlik")
            except:
                loops=False  
        if driver.find_elements_by_class_name("inlinediv"):
            driver.find_elements_by_class_name("inlinediv")[1].find_element_by_tag_name('input').send_keys(keyword)
            time.sleep(5)	
            driver.find_element_by_css_selector("input[value='Search Lots']").click()
            time.sleep(10)
            auctionName=driver.find_element_by_xpath("//*[@class='DNNModuleContent ModAIAuctionCatalogC']/div[2]/div[1]/h3[1]/span[1]").text.split('-')[0].strip()
        else:
            loops=False 
        while loops:
            if (len(driver.find_element_by_css_selector("table[class='catalogTable']").find_elements_by_tag_name('tr')[1:]))==0:
                print("no data available ")
                loops=False
            else:
                print(len(driver.find_elements_by_css_selector("tr[class^='item-row']")))
                for prod in driver.find_elements_by_css_selector("tr[class^='item-row']"):
                    #print(prod.text)
                    try:
                        Img_URL=prod.find_element_by_css_selector("img[name='lot-image']").get_attribute('src')
                    except:
                        try:
                            Img_URL=prod.find_element_by_css_selector("td[class='thumbnail']").find_element_by_tag_name('img').get_attribute('src')
                        except:						
                            Img_URL="No Photos Available"
                    #print(Img_URL)
                    try:
                        Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("td[class='description']").text.split('\n')[0])+"\""
                    except:						
                        Item_Name="\""+removeSpecialChars(prod.find_element_by_css_selector("td[class='description']").text)+"\""
                    #print(Item_Name)					
                    try:
                        Lot_No=prod.find_elements_by_tag_name('td')[0].text+'_'+auctionName
                    except:
                        try:
                            Lot_No=prod.get_attribute('data-id')+'_'+auctionName
                        except:						
                            Lot_No="N/A"
                    #print(Lot_No)                    
                    try:
                        Description="\""+removeSpecialChars(prod.find_element_by_css_selector("td[class='description']").text)+"\""
                    except:
                        Description='N/A'
                    #print(Description)                      
                    URL="N/A"
                    #print(URL)
                    try:
                        Location=prod.find_element_by_css_selector("td[class='location']").text
                    except:
                        Location='N/A'					
                    #print(Location) 
                    try:
                        AuctionDate=driver.find_element_by_xpath("//strong[contains(text(), ' Close Per Minute beginning on')]").find_element_by_xpath("..").text.split('Close Per Minute beginning on')[1].strip()
                    except:
                        try:
                            AuctionDate=driver.find_element_by_xpath("//*[@class='DNNModuleContent ModAIAuctionCatalogC']/div[2]/div[1]/p[1]/strong[1]/span[2]").text.strip()
                        except:						
                            AuctionDate="N/A"							
                    #print(AuctionDate) 					
                    Auction_Type='For Auction'
                    Auctioneer='thebranfordgroup'
                    data.append([Lot_No,Item_Name,Description,Location,Auction_Type,AuctionDate,Auctioneer,URL,Img_URL])
                    #print("*"*100)
                try:
                    #driver.find_element_by_xpath("//a[contains(text(), '')]").click()
                    driver.find_element_by_link_text("Next Page").click()
                    time.sleep(4)
                except:
                    pass					
            loops=False
            
        if len(data)==0:
            driver.close()
        else:
            datadf=pd.DataFrame(data,columns=['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL'])
            datadf = datadf[['Lot_No', 'Item_Name','Description', 'Location', 'Auction_Type', 'AuctionDate', 'Auctioneer', 'URL', 'Img_URL']]            
            FinalInsertedCountDF=datadf	
            lengthOfDataFrame=datadf				
            datadf.to_csv(os.path.join(processeddataFloderpath,'thebranfordgroup_'+keyword+'.csv'),index=False)
            driver.close()
        return [len(lengthOfDataFrame),FinalInsertedCountDF]			
    else:	
        driver.close()	
    return [len(lengthOfDataFrame),FinalInsertedCountDF]		