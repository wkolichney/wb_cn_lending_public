import pandas as pd
# wb projects
xls = pd.ExcelFile("C:/Users/wkolichn/global_china_initiative/wb_cn_lending/dataset/import/api/wb_project.xlsx")
proj_import = xls.parse("World Bank Projects", skiprows=2)