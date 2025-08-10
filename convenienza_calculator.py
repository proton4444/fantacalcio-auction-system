import pandas as pd
import ast
import math
from typing import Dict, List

# Skills scoring from fantacalciopedia
SKILLS_SCORES = {
    "Fuoriclasse": 1,
    "Titolare": 3,
    "Buona Media": 2,
    "Goleador": 4,
    "Assistman": 2,
    "Piazzati": 2,
    "Rigorista": 5,
    "Giovane talento": 2,
    "Panchinaro": -4,
    "Falloso": -2,
    "Outsider": 2,
}

class ConvenienzaCalculator:
    """Calculate 'convenienza today' value based on fantacalcio-py methodology"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.prepare_data()
    
    def prepare_data(self):
        """Clean and prepare data for convenienza calculation"""
        # Replace 'nd' values with 0
        for col in self.df.columns:
            self.df.loc[self.df[col] == "nd", col] = 0
            
        # Ensure numeric columns
        numeric_cols = ['Qt.A', 'FVM', 'Pv', 'Gf', 'Gs', 'Rp', 'Rc', 'R+', 'R-', 'Ass', 'Amm', 'Esp']
        for col in numeric_cols:
            if col in self.df.columns:
                self.df[col] = pd.to_numeric(self.df[col], errors='coerce').fillna(0)
    
    def calculate_convenienza_today(self) -> List[float]:
        """Calculate convenienza today for all players"""
        results = []
        
        # Find max games played for normalization
        max_games = 1
        if 'Pv' in self.df.columns:
            max_games = max(self.df['Pv'].max(), 1)
        
        for index, row in self.df.iterrows():
            convenienza = self._calculate_player_convenienza(row, max_games)
            results.append(convenienza)
        
        return results
    
    def _calculate_player_convenienza(self, row: pd.Series, max_games: int) -> float:
        """Calculate convenienza for a single player"""
        convenienza = 0.0
        
        # Base price (quotazione)
        price = float(row.get('Qt.A', 1))
        if price == 0:
            price = 1  # Avoid division by zero
        
        # FVM factor (performance rating)
        fvm = float(row.get('FVM', 0))
        fvm_factor = fvm * 0.3 / 100  # 30% weight for FVM
        
        # Games played factor
        games_played = int(row.get('Pv', 0))
        games_factor = games_played / max_games if max_games > 0 else 0
        
        # Base convenienza calculation
        # Higher FVM and more games = better value
        # Lower price = better convenienza
        base_convenienza = (fvm_factor + games_factor) / (price / 10)
        convenienza += base_convenienza
        
        # Goals and assists bonus (for offensive players)
        goals = int(row.get('Gf', 0))
        assists = int(row.get('Ass', 0))
        offensive_bonus = (goals * 0.5 + assists * 0.3) / max(games_played, 1)
        convenienza += offensive_bonus
        
        # Clean sheets bonus (for defensive players)
        if 'Gs' in row and row.get('RM', '').startswith(('Por', 'Dd', 'Dc', 'Ds')):
            clean_sheets = int(row.get('Gs', 0))
            defensive_bonus = clean_sheets * 0.2 / max(games_played, 1)
            convenienza += defensive_bonus
        
        # Penalties bonus
        penalties = int(row.get('Rp', 0))
        penalty_bonus = penalties * 0.8
        convenienza += penalty_bonus
        
        # Negative factors
        yellow_cards = int(row.get('Amm', 0))
        red_cards = int(row.get('Esp', 0))
        discipline_penalty = (yellow_cards * 0.1 + red_cards * 0.5) / max(games_played, 1)
        convenienza -= discipline_penalty
        
        # Polyvalence bonus
        roles = str(row.get('RM', '')).split(';')
        if len(roles) > 1:
            convenienza += (len(roles) - 1) * 0.5
        
        # Team quality factor
        top_teams = ['Inter', 'Juventus', 'Milan', 'Napoli', 'Atalanta', 'Roma', 'Lazio']
        if row.get('Squadra', '') in top_teams:
            convenienza += 0.3
        
        return round(convenienza, 2)
    
    def add_convenienza_to_dataframe(self) -> pd.DataFrame:
        """Add convenienza today column to dataframe"""
        self.df['Convenienza_Today'] = self.calculate_convenienza_today()
        return self.df
    
    def get_top_convenienza_by_role(self, role: str, top_n: int = 10) -> pd.DataFrame:
        """Get top N players by convenienza for a specific role"""
        df_with_convenienza = self.add_convenienza_to_dataframe()
        
        # Filter by role
        role_players = df_with_convenienza[df_with_convenienza['RM'].str.contains(role, na=False)]
        
        # Sort by convenienza and return top N
        return role_players.nlargest(top_n, 'Convenienza_Today')
    
    def generate_convenienza_report(self) -> Dict:
        """Generate a comprehensive convenienza report"""
        df_with_convenienza = self.add_convenienza_to_dataframe()
        
        roles = ['Por', 'Dd', 'Dc', 'Ds', 'E', 'M', 'C', 'W', 'T', 'A', 'Pc']
        report = {}
        
        for role in roles:
            top_players = self.get_top_convenienza_by_role(role, 5)
            if not top_players.empty:
                report[role] = {
                    'count': len(top_players),
                    'top_players': top_players[['Nome', 'Squadra', 'Qt.A', 'FVM', 'Convenienza_Today']].to_dict('records'),
                    'avg_convenienza': top_players['Convenienza_Today'].mean(),
                    'avg_price': top_players['Qt.A'].mean()
                }
        
        return report

def main():
    """Example usage"""
    import yaml
    
    # Load data
    cfg = yaml.safe_load(open("config.yaml"))
    df = pd.read_excel(cfg["excel_path"], header=1)
    
    # Calculate convenienza
    calculator = ConvenienzaCalculator(df)
    report = calculator.generate_convenienza_report()
    
    # Print report
    print("=== CONVENIENZA TODAY REPORT ===")
    for role, data in report.items():
        print(f"\n{role} - Top 5 by Convenienza:")
        for player in data['top_players']:
            print(f"  {player['Nome']} ({player['Squadra']}) - Price: {player['Qt.A']}, FVM: {player['FVM']}, Convenienza: {player['Convenienza_Today']}")
        print(f"  Average Convenienza: {data['avg_convenienza']:.2f}")
        print(f"  Average Price: {data['avg_price']:.1f}")

if __name__ == "__main__":
    main()