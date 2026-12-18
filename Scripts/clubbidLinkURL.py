import os
import time
import sys
from selenium import webdriver
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import pandas as pd
import re
from selenium.webdriver.common.action_chains import ActionChains
import numpy as np
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from datetime import datetime
import glob
from selenium.webdriver.chrome.options import Options
options = Options()
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from path import Path
import logging
from csv import writer
import csv
from selenium.common.exceptions import TimeoutException
import configparser
config = configparser.RawConfigParser()
##Get Configuration Details  
config.read('../conf/expert.properties')
rawdataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.raw.path');
processeddataFloderpath=config.get('GlobalConfig', 'expert.global.datafloder.processed.path');
chromeDriverPath=config.get('GlobalConfig', 'expert.global.chromedriver.path');
from filterScripts import filterdataframe,removeSpecialChars
def clubbidLinkURL(auctionsURLs):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get('https://clubbid.com/')
    time.sleep(10)
    totalnoofproducts = 0
    noOfAuctions=0
    auctionsURLs=[]
    try:
        noOfAuctions=int(len(driver.find_elements_by_css_selector("div[class='vc_row wpb_row vc_row-fluid homepage-black-box']")))
        time.sleep(2)    		
    except:
        noOfAuctions=0
    if noOfAuctions>0:        
        actions = ActionChains(driver)
        #actions.move_to_element(driver.find_elements_by_css_selector("div[class='vc_row wpb_row vc_row-fluid homepage-black-box']")).perform()
        for prodDiv in driver.find_elements_by_css_selector("div[class='vc_row wpb_row vc_row-fluid homepage-black-box']"):            
            actions.move_to_element(prodDiv).perform()
            time.sleep(10)
            try:
                auctionName=prodDiv.find_element_by_css_selector("h2[class='vc_custom_heading wpb_animate_when_almost_visible wpb_bounceInLeft bounceInLeft wpb_start_animation animated']").text.split('Upcoming')[1]
            except:
                try:
                    auctionName=prodDiv.find_element_by_css_selector("h2[class='vc_custom_heading wpb_animate_when_almost_visible wpb_bounceInLeft bounceInLeft wpb_start_animation animated']").text.split('Absolute')[1]
                except: 
                    auctionName=prodDiv.find_element_by_css_selector("h2[class='vc_custom_heading wpb_animate_when_almost_visible wpb_bounceInLeft bounceInLeft wpb_start_animation animated']").text
            print("auctionName",auctionName)
            for prod in prodDiv.find_element_by_css_selector("div[class='wpb_column vc_column_container vc_col-sm-8']").find_elements_by_css_selector("a[class='vc_general vc_btn3 vc_btn3-size-md vc_btn3-shape-rounded vc_btn3-style-flat vc_btn3-color-primary']"):
                auctionURL=prod.get_attribute('href')
                try:
                    auctionDay=prod.text.split('-')[1]	
                except:		
                	auctionDay=''				
                auctionCatalog=prod.text
                auctionCatalogLen=auctionCatalog.find("BID LOTS")		
                if(auctionCatalogLen>0):
                    auctionNameAndURL=auctionURL+'_'+auctionName+'-'+auctionDay
                    print("auctionNameAndURL",auctionNameAndURL)
                    auctionsURLs.append(auctionNameAndURL) 
        driver.close()
        return auctionsURLs
	
	