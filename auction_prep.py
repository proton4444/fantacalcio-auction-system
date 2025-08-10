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
# This ensures high convenienza players are prioritized for selection
for role in role_players:
    role_players[role] = sorted(role_players[role], 
                               key=lambda x: (x.get("convenienza_today", 0), x["auction_value"]), 
                               reverse=True)

class AuctionStrategy:
    def __init__(self, budget, primary_module, backup_module):
        self.budget = budget
        self.primary_module = primary_module
        self.backup_module = backup_module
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
            "Auction_Value": player.get("auction_value", player["price"])
        })
        self.total_bid_amount += bid_amount
        return True
        
    def generate_sealed_bids(self):
        print(f"=== GENERATING 28 CONVENIENZA-DRIVEN SEALED BIDS ===")
        print(f"Budget: {self.budget} | Primary: {self.primary_module} | Backup: {self.backup_module}")
        
        # CONVENIENZA-FIRST BUDGET ALLOCATION
        # Allocate more budget to high convenienza players
        premium_budget = int(self.budget * 0.50)    # 50% for premium convenienza players (≥1.0)
        good_budget = int(self.budget * 0.30)       # 30% for good convenienza players (≥0.8)
        remaining_budget = self.budget - premium_budget - good_budget  # 20% for others
        
        print(f"\nCONVENIENZA-DRIVEN Budget allocation:")
        print(f"Premium convenienza (≥1.0): {premium_budget} credits")
        print(f"Good convenienza (≥0.8): {good_budget} credits")
        print(f"Remaining players: {remaining_budget} credits")
        
        # Get all players sorted by convenienza
        all_players = df.to_dict('records')
        all_players = sorted(all_players, key=lambda x: x.get("convenienza_today", 0), reverse=True)
        
        selected_players = []
        required_roles = MODULES[self.primary_module]
        role_counts = {role: 0 for role in required_roles.keys()}
        
        # Phase 1: PREMIUM CONVENIENZA PLAYERS (≥1.0)
        print("\n=== PHASE 1: PREMIUM CONVENIENZA PLAYERS (≥1.0) ===")
        premium_players = [p for p in all_players if p.get("convenienza_today", 0) >= 1.0]
        
        for player in premium_players:
            if len(selected_players) >= 15:  # Limit premium selections
                break
                
            player_roles = str(player["RM"]).split(";")
            can_use = False
            
            # Check if we need this player for any role
            for role in player_roles:
                role = role.strip()
                if role in required_roles and role_counts[role] < required_roles[role] * 2:  # Allow 2x coverage
                    can_use = True
                    break
            
            if can_use:
                # AGGRESSIVE BIDDING for premium convenienza
                convenienza_boost = (player.get("convenienza_today", 0) - 1.0) * 15  # Extra boost per point above 1.0
                bid = min(player["price"] + 10 + convenienza_boost, premium_budget // 8)
                
                if bid >= player["price"] and self.add_bid(player, bid, "HIGH", f"Premium Conv: {player.get('convenienza_today', 0):.2f}"):
                    selected_players.append(player["Nome"])
                    # Update role counts
                    for role in player_roles:
                        role = role.strip()
                        if role in role_counts:
                            role_counts[role] += 1
                    print(f"Premium: {player['Nome']} ({player['RM']}) - Conv: {player.get('convenienza_today', 0):.2f} - Bid: {bid}")
        
        # Phase 2: GOOD CONVENIENZA PLAYERS (≥0.8)
        print("\n=== PHASE 2: GOOD CONVENIENZA PLAYERS (≥0.8) ===")
        good_players = [p for p in all_players if 0.8 <= p.get("convenienza_today", 0) < 1.0 and p["Nome"] not in selected_players]
        
        for player in good_players:
            if len(selected_players) >= 22:  # Leave room for essential roles
                break
                
            player_roles = str(player["RM"]).split(";")
            can_use = False
            
            for role in player_roles:
                role = role.strip()
                if role in required_roles and role_counts[role] < required_roles[role] * 1.5:
                    can_use = True
                    break
            
            if can_use:
                # SOLID BIDDING for good convenienza
                bid = min(player["price"] + 5, good_budget // 8)
                
                if bid >= player["price"] and self.add_bid(player, bid, "MEDIUM", f"Good Conv: {player.get('convenienza_today', 0):.2f}"):
                    selected_players.append(player["Nome"])
                    for role in player_roles:
                        role = role.strip()
                        if role in role_counts:
                            role_counts[role] += 1
                    print(f"Good: {player['Nome']} ({player['RM']}) - Conv: {player.get('convenienza_today', 0):.2f} - Bid: {bid}")
        
        # Phase 3: Fill essential roles if needed
        print("\n=== PHASE 3: ESSENTIAL ROLE COMPLETION ===")
        for role, required_count in required_roles.items():
            if role_counts[role] < required_count:
                available = [p for p in role_players.get(role, []) if p["Nome"] not in selected_players]
                needed = required_count - role_counts[role]
                
                for i in range(min(needed, len(available))):
                    if len(selected_players) >= 28:
                        break
                    player = available[i]
                    bid = min(player["price"] + 2, remaining_budget // 6)
                    if self.add_bid(player, bid, "LOW", f"Essential {role}"):
                         selected_players.append(player["Nome"])
                         role_counts[role] += 1
                         print(f"Essential {role}: {player['Nome']} - Conv: {player.get('convenienza_today', 0):.2f} - Bid: {bid}")
        
        # Phase 4: Fill remaining spots with highest convenienza available
        print("\n=== PHASE 4: FINAL CONVENIENZA OPTIMIZATION ===")
        remaining_players = [p for p in all_players if p["Nome"] not in selected_players]
        
        for player in remaining_players:
            if len(selected_players) >= 28:
                break
            
            # Final spots go to highest convenienza regardless of role
            bid = min(player["price"] + 1, remaining_budget // (28 - len(selected_players)))
            if bid >= player["price"] and self.add_bid(player, bid, "LOW", f"Conv Fill: {player.get('convenienza_today', 0):.2f}"):
                selected_players.append(player["Nome"])
                print(f"Final: {player['Nome']} ({player['RM']}) - Conv: {player.get('convenienza_today', 0):.2f} - Bid: {bid}")
        
        # Summary
        total_spent = sum([bid["Bid_Amount"] for bid in self.bids])
        avg_convenienza = sum([bid.get("Convenienza_Today", 0) for bid in self.bids]) / len(self.bids) if self.bids else 0
        
        print(f"\n=== CONVENIENZA-DRIVEN AUCTION SUMMARY ===")
        print(f"Total players selected: {len(self.bids)}")
        print(f"Total budget allocated: {total_spent}/{self.budget}")
        print(f"Average convenienza: {avg_convenienza:.3f}")
        print(f"Premium players (≥1.0): {len([b for b in self.bids if b.get('Convenienza_Today', 0) >= 1.0])}")
        print(f"Good players (≥0.8): {len([b for b in self.bids if 0.8 <= b.get('Convenienza_Today', 0) < 1.0])}")
        
        return self.bids
    
    def export_bids(self, filename="sealed_bids_round1.csv"):
        # Ensure output directory exists
        os.makedirs("output/bids", exist_ok=True)
        filepath = os.path.join("output/bids", filename)
        
        df_bids = pd.DataFrame(self.bids)
        df_bids = df_bids.sort_values(["Priority", "Bid_Amount"], ascending=[True, False])
        df_bids.to_csv(filepath, index=False)
        
        print(f"\n=== AUCTION SUMMARY ===")
        print(f"Total bids: {len(self.bids)}")
        print(f"Total budget allocated: {self.total_bid_amount}/{self.budget}")
        print(f"Average bid: {self.total_bid_amount/len(self.bids):.1f}")
        
        priority_summary = df_bids.groupby("Priority").agg({
            "Bid_Amount": ["count", "sum", "mean"]
        }).round(1)
        print("\nBy priority:")
        print(priority_summary)
        
        # Check goalkeeper limit
        gk_bids = len([b for b in self.bids if "Por" in b["Role"]])
        print(f"\nGoalkeeper bids: {gk_bids}/{cfg['max_gk']} (max allowed in Round 1: 2)")
        
        print(f"\nBids exported to {filepath}")
        return filepath

# Execute auction preparation
strategy = AuctionStrategy(
    budget=cfg["budget"],
    primary_module=cfg["modules"]["primary"],
    backup_module=cfg["modules"]["backup"]
)

bids = strategy.generate_sealed_bids()
filename = strategy.export_bids()

print(f"\n=== READY FOR ROUND 1 SEALED BID AUCTION ===")
print(f"Submit all 28 bids from {filename}")
print("Remember: Maximum 2 goalkeeper bids allowed in Round 1!")