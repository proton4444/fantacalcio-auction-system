import pandas as pd
import yaml
from collections import defaultdict
import math
import os
from convenienza_calculator import ConvenienzaCalculator

# Load configuration and data
cfg = yaml.safe_load(open("config.yaml"))
df = pd.read_excel(cfg["excel_path"], header=1)

# Clean and prepare data
df = df.dropna(subset=['Nome'])
df["price"] = pd.to_numeric(df["Qt.A"], errors="coerce").fillna(0)
df["fvm"] = pd.to_numeric(df["FVM"], errors="coerce").fillna(0)
df = df[df["price"] > 0]  # Remove players without price

# Enhanced scoring system with convenienza today
def calculate_auction_value(row):
    base_price = row["price"]
    convenienza_value = row.get("convenienza_today", 0)
    
    # CONVENIENZA TODAY IS NOW THE PRIMARY FACTOR
    # Scale convenienza impact dramatically - this is the main driver
    if convenienza_value >= 1.0:
        convenienza_multiplier = 2.5 + (convenienza_value - 1.0) * 2.0  # 2.5x to 4.5x for excellent values
    elif convenienza_value >= 0.8:
        convenienza_multiplier = 1.8 + (convenienza_value - 0.8) * 3.5  # 1.8x to 2.5x for good values
    elif convenienza_value >= 0.6:
        convenienza_multiplier = 1.2 + (convenienza_value - 0.6) * 3.0  # 1.2x to 1.8x for fair values
    else:
        convenienza_multiplier = 0.5 + convenienza_value * 1.17  # 0.5x to 1.2x for poor values
    
    # Secondary factors (much reduced impact)
    roles = str(row["RM"]).split(";")
    poly_multiplier = 1 + (len(roles) - 1) * (cfg["polyvalence_bonus"] * 0.5)  # Reduced polyvalence impact
    
    fvm_factor = 1 + (row["fvm"] / 100) * 0.15  # Reduced FVM impact from 30% to 15%
    
    top_teams = ["Inter", "Juventus", "Milan", "Napoli", "Atalanta", "Roma", "Lazio"]
    team_factor = 1.05 if row["Squadra"] in top_teams else 1.0  # Reduced team factor
    
    return base_price * convenienza_multiplier * poly_multiplier * fvm_factor * team_factor

# Calculate convenienza today
calculator = ConvenienzaCalculator(df)
df = calculator.add_convenienza_to_dataframe()

# Rename for consistency
df["convenienza_today"] = df["Convenienza_Today"]
df["auction_value"] = df.apply(calculate_auction_value, axis=1)

# Define tactical modules
MODULES = {
    "4-2-3-1": {"Por": 1, "Dd": 1, "Dc": 2, "Ds": 1, "M": 2, "C": 1, "W": 2, "Pc": 1},
    "4-4-2": {"Por": 1, "Dd": 1, "Dc": 2, "Ds": 1, "E": 2, "C": 2, "Pc": 2},
    "3-5-2": {"Por": 1, "Dc": 3, "E": 2, "C": 3, "Pc": 2}
}

# Categorize players by roles
role_players = defaultdict(list)
for _, player in df.iterrows():
    roles = str(player["RM"]).split(";")
    for role in roles:
        role_players[role.strip()].append(player.to_dict())

# Sort players by CONVENIENZA TODAY first, then auction value
for role in role_players:
    role_players[role] = sorted(role_players[role], 
                               key=lambda x: (x.get("convenienza_today", 0), x["auction_value"]), 
                               reverse=True)

class MultiAuctionStrategy:
    def __init__(self, budget, module, strategy_type):
        self.budget = budget
        self.module = module
        self.strategy_type = strategy_type  # 'conservative', 'aggressive', 'balanced'
        self.bids = []
        self.total_bid_amount = 0
        
    def add_bid(self, player, bid_amount, priority, notes=""):
        if len(self.bids) >= 28:
            print("Maximum 28 bids reached!")
            return False
            
        if self.total_bid_amount + bid_amount > self.budget:
            print(f"Budget exceeded! Remaining: {self.budget - self.total_bid_amount}")
            return False
            
        self.bids.append({
            "Player": player["Nome"],
            "Team": player["Squadra"],
            "Role": player["RM"],
            "Market_Price": player["price"],
            "Bid_Amount": bid_amount,
            "Priority": priority,
            "Notes": notes,
            "FVM": player["fvm"],
            "Convenienza_Today": player.get("convenienza_today", 0),
            "Auction_Value": player.get("auction_value", player["price"]),
            "Strategy_Type": self.strategy_type
        })
        self.total_bid_amount += bid_amount
        return True

    def generate_conservative_strategy(self):
        """Conservative strategy: Focus on safe picks with good convenienza, avoid overpaying"""
        print(f"=== CONSERVATIVE STRATEGY FOR {self.module} ===")
        print("Focus: Safe picks, good convenienza, minimal risk")
        
        # Conservative budget allocation - more balanced
        premium_budget = int(self.budget * 0.35)    # 35% for premium
        good_budget = int(self.budget * 0.40)       # 40% for good
        remaining_budget = self.budget - premium_budget - good_budget  # 25% for others
        
        all_players = df.to_dict('records')
        all_players = sorted(all_players, key=lambda x: x.get("convenienza_today", 0), reverse=True)
        
        selected_players = []
        required_roles = MODULES[self.module]
        role_counts = {role: 0 for role in required_roles.keys()}
        
        # Phase 1: Premium convenienza players (conservative bidding)
        premium_players = [p for p in all_players if p.get("convenienza_today", 0) >= 1.0]
        
        for player in premium_players:
            if len(selected_players) >= 12:  # Conservative limit
                break
                
            player_roles = str(player["RM"]).split(";")
            can_use = any(role.strip() in required_roles and role_counts[role.strip()] < required_roles[role.strip()] * 1.5 
                         for role in player_roles)
            
            if can_use:
                # Conservative bidding - market price + small premium
                bid = min(player["price"] + 3, premium_budget // 10)
                
                if bid >= player["price"] and self.add_bid(player, bid, "MEDIUM", f"Conservative Premium: {player.get('convenienza_today', 0):.2f}"):
                    selected_players.append(player["Nome"])
                    for role in player_roles:
                        role = role.strip()
                        if role in role_counts:
                            role_counts[role] += 1
        
        # Phase 2: Good convenienza players
        good_players = [p for p in all_players if 0.7 <= p.get("convenienza_today", 0) < 1.0 and p["Nome"] not in selected_players]
        
        for player in good_players:
            if len(selected_players) >= 20:
                break
                
            player_roles = str(player["RM"]).split(";")
            can_use = any(role.strip() in required_roles and role_counts[role.strip()] < required_roles[role.strip()] * 1.3 
                         for role in player_roles)
            
            if can_use:
                bid = min(player["price"] + 2, good_budget // 12)
                
                if bid >= player["price"] and self.add_bid(player, bid, "MEDIUM", f"Conservative Good: {player.get('convenienza_today', 0):.2f}"):
                    selected_players.append(player["Nome"])
                    for role in player_roles:
                        role = role.strip()
                        if role in role_counts:
                            role_counts[role] += 1
        
        # Phase 3: Fill essential roles with safe picks
        self._fill_essential_roles(selected_players, role_counts, required_roles, remaining_budget, "Conservative")
        
        return self.bids

    def generate_aggressive_strategy(self):
        """Aggressive strategy: Go big on top convenienza players, higher risk/reward"""
        print(f"=== AGGRESSIVE STRATEGY FOR {self.module} ===")
        print("Focus: Top convenienza players, high bids, maximum value")
        
        # Aggressive budget allocation - front-loaded but sustainable
        premium_budget = int(self.budget * 0.50)    # 50% for premium
        good_budget = int(self.budget * 0.30)       # 30% for good
        remaining_budget = self.budget - premium_budget - good_budget  # 20% for others
        
        all_players = df.to_dict('records')
        all_players = sorted(all_players, key=lambda x: x.get("convenienza_today", 0), reverse=True)
        
        selected_players = []
        required_roles = MODULES[self.module]
        role_counts = {role: 0 for role in required_roles.keys()}
        
        # Phase 1: Aggressive bidding on premium players
        premium_players = [p for p in all_players if p.get("convenienza_today", 0) >= 0.9]
        
        for player in premium_players:
            if len(selected_players) >= 18:  # Aggressive limit
                break
                
            player_roles = str(player["RM"]).split(";")
            can_use = any(role.strip() in required_roles and role_counts[role.strip()] < required_roles[role.strip()] * 2.5 
                         for role in player_roles)
            
            if can_use:
                # Aggressive bidding - moderate premium to ensure 28 players
                convenienza_boost = max(0, (player.get("convenienza_today", 0) - 0.9) * 10)
                bid = min(player["price"] + 5 + convenienza_boost, premium_budget // 10)
                
                if bid >= player["price"] and self.add_bid(player, bid, "HIGH", f"Aggressive Premium: {player.get('convenienza_today', 0):.2f}"):
                    selected_players.append(player["Nome"])
                    for role in player_roles:
                        role = role.strip()
                        if role in role_counts:
                            role_counts[role] += 1
        
        # Phase 2: Selective good players
        good_players = [p for p in all_players if 0.75 <= p.get("convenienza_today", 0) < 0.9 and p["Nome"] not in selected_players]
        
        for player in good_players:
            if len(selected_players) >= 24:
                break
                
            player_roles = str(player["RM"]).split(";")
            can_use = any(role.strip() in required_roles and role_counts[role.strip()] < required_roles[role.strip()] * 1.2 
                         for role in player_roles)
            
            if can_use:
                bid = min(player["price"] + 4, good_budget // 8)
                
                if bid >= player["price"] and self.add_bid(player, bid, "MEDIUM", f"Aggressive Good: {player.get('convenienza_today', 0):.2f}"):
                    selected_players.append(player["Nome"])
                    for role in player_roles:
                        role = role.strip()
                        if role in role_counts:
                            role_counts[role] += 1
        
        # Phase 3: Fill remaining with budget picks
        self._fill_essential_roles(selected_players, role_counts, required_roles, remaining_budget, "Aggressive")
        
        return self.bids

    def generate_balanced_strategy(self):
        """Balanced strategy: Mix of safe and aggressive picks, optimal risk/reward"""
        print(f"=== BALANCED STRATEGY FOR {self.module} ===")
        print("Focus: Optimal mix of safety and value, balanced risk")
        
        # Balanced budget allocation - original approach
        premium_budget = int(self.budget * 0.50)    # 50% for premium
        good_budget = int(self.budget * 0.30)       # 30% for good
        remaining_budget = self.budget - premium_budget - good_budget  # 20% for others
        
        all_players = df.to_dict('records')
        all_players = sorted(all_players, key=lambda x: x.get("convenienza_today", 0), reverse=True)
        
        selected_players = []
        required_roles = MODULES[self.module]
        role_counts = {role: 0 for role in required_roles.keys()}
        
        # Phase 1: Balanced premium selection
        premium_players = [p for p in all_players if p.get("convenienza_today", 0) >= 1.0]
        
        for player in premium_players:
            if len(selected_players) >= 15:  # Balanced limit
                break
                
            player_roles = str(player["RM"]).split(";")
            can_use = any(role.strip() in required_roles and role_counts[role.strip()] < required_roles[role.strip()] * 2 
                         for role in player_roles)
            
            if can_use:
                # Balanced bidding
                convenienza_boost = (player.get("convenienza_today", 0) - 1.0) * 10
                bid = min(player["price"] + 6 + convenienza_boost, premium_budget // 8)
                
                if bid >= player["price"] and self.add_bid(player, bid, "HIGH", f"Balanced Premium: {player.get('convenienza_today', 0):.2f}"):
                    selected_players.append(player["Nome"])
                    for role in player_roles:
                        role = role.strip()
                        if role in role_counts:
                            role_counts[role] += 1
        
        # Phase 2: Balanced good players
        good_players = [p for p in all_players if 0.8 <= p.get("convenienza_today", 0) < 1.0 and p["Nome"] not in selected_players]
        
        for player in good_players:
            if len(selected_players) >= 22:
                break
                
            player_roles = str(player["RM"]).split(";")
            can_use = any(role.strip() in required_roles and role_counts[role.strip()] < required_roles[role.strip()] * 1.5 
                         for role in player_roles)
            
            if can_use:
                bid = min(player["price"] + 3, good_budget // 8)
                
                if bid >= player["price"] and self.add_bid(player, bid, "MEDIUM", f"Balanced Good: {player.get('convenienza_today', 0):.2f}"):
                    selected_players.append(player["Nome"])
                    for role in player_roles:
                        role = role.strip()
                        if role in role_counts:
                            role_counts[role] += 1
        
        # Phase 3: Fill essential roles
        self._fill_essential_roles(selected_players, role_counts, required_roles, remaining_budget, "Balanced")
        
        return self.bids

    def _fill_essential_roles(self, selected_players, role_counts, required_roles, remaining_budget, strategy_name):
        """Helper method to fill essential roles"""
        # Fill essential roles if needed
        for role, required_count in required_roles.items():
            if role_counts[role] < required_count:
                available = [p for p in role_players.get(role, []) if p["Nome"] not in selected_players]
                needed = required_count - role_counts[role]
                
                for i in range(min(needed, len(available))):
                    if len(selected_players) >= 28:
                        break
                    player = available[i]
                    # More flexible bidding for essential roles
                    available_budget = self.budget - self.total_bid_amount
                    spots_remaining = 28 - len(selected_players)
                    max_per_spot = max(1, available_budget // spots_remaining) if spots_remaining > 0 else 1
                    bid = min(player["price"] + 1, max_per_spot)
                    
                    if bid >= player["price"] and self.add_bid(player, bid, "LOW", f"{strategy_name} Essential {role}"):
                        selected_players.append(player["Nome"])
                        role_counts[role] += 1
        
        # Fill remaining spots with best available
        all_players = df.to_dict('records')
        all_players = sorted(all_players, key=lambda x: x.get("convenienza_today", 0), reverse=True)
        remaining_players = [p for p in all_players if p["Nome"] not in selected_players]
        
        for player in remaining_players:
            if len(selected_players) >= 28:
                break
            
            # Dynamic budget allocation for remaining spots
            available_budget = self.budget - self.total_bid_amount
            spots_remaining = 28 - len(selected_players)
            max_per_spot = max(1, available_budget // spots_remaining) if spots_remaining > 0 else 1
            bid = min(player["price"] + 1, max_per_spot)
            
            # If we can't afford the player at market price, try at market price exactly
            if bid < player["price"] and available_budget >= player["price"]:
                bid = player["price"]
            
            if bid >= player["price"] and self.add_bid(player, bid, "LOW", f"{strategy_name} Fill"):
                selected_players.append(player["Nome"])

    def export_bids(self, filename_suffix=""):
        """Export bids to CSV file"""
        if not self.bids:
            print("No bids to export!")
            return None
            
        # Create output directory if it doesn't exist
        os.makedirs("output/strategies", exist_ok=True)
        
        # Create filename
        filename = f"output/strategies/{self.module}_{self.strategy_type}_strategy{filename_suffix}.csv"
        
        # Convert to DataFrame and export
        bids_df = pd.DataFrame(self.bids)
        bids_df.to_csv(filename, index=False)
        
        # Summary
        total_spent = sum([bid["Bid_Amount"] for bid in self.bids])
        avg_convenienza = sum([bid.get("Convenienza_Today", 0) for bid in self.bids]) / len(self.bids) if self.bids else 0
        
        print(f"\n=== {self.strategy_type.upper()} STRATEGY SUMMARY ===\n")
        print(f"Module: {self.module}")
        print(f"Strategy: {self.strategy_type}")
        print(f"Total players: {len(self.bids)}")
        print(f"Budget used: {total_spent}/{self.budget} ({total_spent/self.budget*100:.1f}%)")
        print(f"Average convenienza: {avg_convenienza:.3f}")
        print(f"Premium players (≥1.0): {len([b for b in self.bids if b.get('Convenienza_Today', 0) >= 1.0])}")
        print(f"Good players (≥0.8): {len([b for b in self.bids if 0.8 <= b.get('Convenienza_Today', 0) < 1.0])}")
        print(f"Exported to: {filename}")
        
        return filename

def generate_all_strategies():
    """Generate all 9 strategies (3 modules × 3 strategies)"""
    strategies = ['conservative', 'aggressive', 'balanced']
    modules = ['4-2-3-1', '4-4-2', '3-5-2']
    
    print("=== GENERATING ALL AUCTION STRATEGIES ===")
    print(f"Modules: {modules}")
    print(f"Strategies: {strategies}")
    print(f"Budget: {cfg['budget']} credits per strategy\n")
    
    generated_files = []
    
    for module in modules:
        print(f"\n{'='*60}")
        print(f"GENERATING STRATEGIES FOR {module}")
        print(f"{'='*60}")
        
        for strategy_type in strategies:
            print(f"\n{'-'*40}")
            strategy = MultiAuctionStrategy(cfg['budget'], module, strategy_type)
            
            if strategy_type == 'conservative':
                strategy.generate_conservative_strategy()
            elif strategy_type == 'aggressive':
                strategy.generate_aggressive_strategy()
            else:  # balanced
                strategy.generate_balanced_strategy()
            
            filename = strategy.export_bids()
            if filename:
                generated_files.append(filename)
    
    print(f"\n{'='*60}")
    print("ALL STRATEGIES GENERATED SUCCESSFULLY!")
    print(f"{'='*60}")
    print(f"Total files created: {len(generated_files)}")
    for file in generated_files:
        print(f"  - {file}")
    
    return generated_files

if __name__ == "__main__":
    generate_all_strategies()