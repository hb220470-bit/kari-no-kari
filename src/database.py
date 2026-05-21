import pandas as pd
import os

class Database:
    def __init__(self, data_path="data/idea_factors.csv", user_path="data/user_factors.csv"):
        self.data_path = data_path
        self.user_path = user_path
        self.df = pd.read_csv(data_path)
        self.user_df = self.load_user_factors()
        
    def load_user_factors(self):
        if os.path.exists(self.user_path):
            return pd.read_csv(self.user_path)
        return pd.DataFrame(columns=['name', 'unit', 'gwp100', 'category'])
    
    def get_all_factors(self):
        # Combine IDEA and User factors
        combined = pd.concat([self.df, self.user_df], ignore_index=True)
        return combined

    def search(self, query):
        if not query:
            return self.get_all_factors()
        
        factors = self.get_all_factors()
        # Simple case-insensitive search
        return factors[factors['name'].str.contains(query, case=False, na=False)]

    def save_user_factor(self, name, unit, gwp100, category="Custom"):
        new_row = pd.DataFrame([{'name': name, 'unit': unit, 'gwp100': gwp100, 'category': category}])
        self.user_df = pd.concat([self.user_df, new_row], ignore_index=True)
        self.user_df.to_csv(self.user_path, index=False, encoding='utf-8-sig')
