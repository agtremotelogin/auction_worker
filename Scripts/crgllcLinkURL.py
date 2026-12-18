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
def crgllcLinkURL(auctionsURLs):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get('https://crgllc.com/')
    time.sleep(10)
    totalnoofproducts = 0
    auctionsURLs=[]
    try:
        driver.find_element_by_xpath("//*[@id='menu-item-2621']/a").click()
        time.sleep(2)		
        driver.find_element_by_xpath("//*[@class='nav-wrapper']/ul/li[2]/a").click()	
        time.sleep(3)        		
    except:
        pass
    #print(len(driver.find_elements_by_css_selector("div[class='cre-bx']")))
    actions = ActionChains(driver)
    for prod in driver.find_elements_by_css_selector("div[class='cre-bx']"):
        actions.move_to_element(prod).perform()
        print(prod.find_element_by_css_selector("div[class='crebr-ttl']").find_element_by_tag_name('a').get_attribute('href'))
        auctionsURLs.append(prod.find_element_by_css_selector("div[class='crebr-ttl']").find_element_by_tag_name('a').get_attribute('href')) 
    driver.close()
    return auctionsURLs
	
	