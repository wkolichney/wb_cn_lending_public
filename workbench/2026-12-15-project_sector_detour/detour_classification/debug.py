import pandas as pd
import config as c
from sqlalchemy import create_engine, text
engine = create_engine('mysql+pymysql://<user>:<password>@localhost/wb_proj_doc_draft')

xls = pd.ExcelFile("C:/Users/wkolichn/global_china_initiative/wb_cn_lending/dataset/import/api/wb_project.xlsx")
sector_import = xls.parse("Sectors", skiprows=1)
sector_df = sector_import.copy()
project_import = pd.read_sql("SELECT * FROM project", con = engine)
project_df = project_import.copy()

major_sector_dict = {k: v[1] for k, v in c.RENAME_MAJOR_SECTOR_DICT.items()}

sector_df = sector_df.replace(major_sector_dict)


print(sector_df.head())