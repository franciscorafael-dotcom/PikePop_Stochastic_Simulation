import pandas as pd
import pathlib

REPO_ROOT = pathlib.Path(__file__).parent.parent
DATA_DIR = REPO_ROOT / "data"
MAX_CAPACITY = 54470 #dam3

df = pd.read_csv(DATA_DIR / "azibo_volume_data.csv")

#checking the first rows
print(df.head())
#checking nulls
print(df.isna().sum())
#delete the nulls *last 2 columns are empty*
df = df.dropna(axis=1)
print(df.head())
#check max value on volume column
print(df['Vol'].max()) #couldn't be more than 54470 dam3, which is the maximum capacity of the reservoir

datas = pd.to_datetime(df["DATA"], format="%d/%m/%Y %H:%M")

df["volume_pct"] = df["Vol"] / MAX_CAPACITY * 100
df["ano"] = datas.dt.year
df["mes"] = datas.dt.month


df_clean = df[df["mes"].isin([3, 5])][["ano", "mes", "volume_pct"]].copy()
df_clean.to_csv(DATA_DIR / "azibo_volume_data_clean.csv", index=False)

print(df_clean.shape)