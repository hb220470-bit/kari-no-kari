import pandas as pd

class LCAModel:
    def __init__(self, database):
        self.db = database

    def calculate_impact(self, items):
        """
        items: list of dicts with {'name': str, 'quantity': float, 'gwp100': float}
        """
        total = 0
        details = []
        for item in items:
            impact = item['quantity'] * item['gwp100']
            total += impact
            details.append({
                'name': item['name'],
                'quantity': item['quantity'],
                'impact': impact
            })
        return total, pd.DataFrame(details)

    def get_factor_info(self, name):
        factors = self.db.get_all_factors()
        match = factors[factors['name'] == name]
        if not match.empty:
            return match.iloc[0].to_dict()
        return None
