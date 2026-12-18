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
from filterScripts import filterdataframe,removeSpecialChars 
def branfordLinkURL(auctionsURLs):    
    driver = webdriver.Chrome(executable_path=chromeDriverPath)
    driver.maximize_window()    
    driver.get('http://thebranfordgroup.com/dnn3/')
    time.sleep(10)
    driver.find_element_by_css_selector("span[id='dnn_dnnNAV_ctldnnNAVt52']").click()	
    time.sleep(10)	
    totalnoofproducts = 0
    auctionsURLs=[]
    print(len(driver.find_element_by_css_selector("div[class='DNNModuleContent ModBFGSalesC']").find_element_by_xpath("..").find_elements_by_tag_name('tr')))
    actions = ActionChains(driver)
    for prod in driver.find_element_by_css_selector("div[class='DNNModuleContent ModBFGSalesC']").find_element_by_xpath("..").find_elements_by_tag_name('tr'):
        actions.move_to_element(prod).perform()
        #print(prod.find_element_by_css_selector("div[class='SaleTitleCompact']").find_element_by_tag_name('a').get_attribute('href'))
        auctionsURLs.append(prod.find_element_by_css_selector("div[class='SaleTitleCompact']").find_element_by_tag_name('a').get_attribute('href')) 
    driver.close()
    return auctionsURLs
	
	