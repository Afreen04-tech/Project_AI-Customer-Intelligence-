#!/usr/bin/env python
# coding: utf-8

# # NexaOps AI ? Exploratory Data Analysis
# 
# This notebook explores customer, sales, and support ticket data.

# In[1]:


from pathlib import Path
import sys

PROJECT_ROOT = Path.cwd().parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.preprocessing.eda import main
print('EDA module imported successfully')


# ## Run the EDA pipeline

# In[2]:


main()

