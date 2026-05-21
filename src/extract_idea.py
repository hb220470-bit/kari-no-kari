import pandas as pd
import os

# IDEA Excelのパス
IDEA_PATH = r"\\pws-nas-2\LaboData\A_研究\03研究設備\02LCA\IDEA\IDEAv2_日本語版.xlsx"
OUTPUT_PATH = "data/idea_factors.csv"

def extract_data():
    print(f"Reading {IDEA_PATH}...")
    # LCIA結果シートを読み込む
    # header=Noneで読み込み、必要な行と列を特定する
    df = pd.read_excel(IDEA_PATH, sheet_name='LCIA結果', header=None)
    
    # データは5行目(index 4)から
    # 0: コード, 1: 名称, 2: 国, 3: 基準量, 4: 単位, 24: GWP100a
    data = df.iloc[4:, [0, 1, 4, 24]].copy()
    data.columns = ['code', 'name', 'unit', 'gwp100']
    
    # 数値変換
    data['gwp100'] = pd.to_numeric(data['gwp100'], errors='coerce')
    
    # 欠損値削除
    data = data.dropna(subset=['name', 'gwp100'])
    
    # 保存
    if not os.path.exists('data'):
        os.makedirs('data')
    
    data.to_csv(OUTPUT_PATH, index=False, encoding='utf-8-sig')
    print(f"Extracted {len(data)} items to {OUTPUT_PATH}")

if __name__ == "__main__":
    extract_data()
