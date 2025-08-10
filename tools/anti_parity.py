import argparse
import pandas as pd
import numpy as np
from pathlib import Path

def apply_anti_parity(df, variance_factor=0.15, min_bid=1, max_budget_pct=0.8):
    """
    Apply anti-parity adjustments to bid amounts to avoid predictable patterns.
    
    Args:
        df: DataFrame with bid data
        variance_factor: How much to vary bids (0.1 = ±10%)
        min_bid: Minimum allowed bid
        max_budget_pct: Maximum percentage of total budget for any single bid
    """
    np.random.seed(42)  # Reproducible randomness
    
    # Calculate total budget from existing bids
    total_budget = df['Bid_Amount'].sum() * 1.25  # Assume we're using ~80% of budget
    max_single_bid = total_budget * max_budget_pct
    
    # Apply variance to each bid
    df_adjusted = df.copy()
    
    for idx, row in df.iterrows():
        original_bid = row['Bid_Amount']
        
        # Generate random variance (-variance_factor to +variance_factor)
        variance = np.random.uniform(-variance_factor, variance_factor)
        
        # Apply variance
        adjusted_bid = original_bid * (1 + variance)
        
        # Apply constraints
        adjusted_bid = max(min_bid, adjusted_bid)
        adjusted_bid = min(max_single_bid, adjusted_bid)
        
        # Always round up to whole numbers
        adjusted_bid = np.ceil(adjusted_bid)
        
        df_adjusted.loc[idx, 'Bid_Amount'] = adjusted_bid
        df_adjusted.loc[idx, 'Original_Bid'] = original_bid
        df_adjusted.loc[idx, 'Variance_Applied'] = variance
    
    # Ensure we don't exceed total budget significantly
    new_total = df_adjusted['Bid_Amount'].sum()
    if new_total > total_budget:
        # Scale down proportionally
        scale_factor = total_budget / new_total
        df_adjusted['Bid_Amount'] = df_adjusted['Bid_Amount'] * scale_factor
        df_adjusted['Bid_Amount'] = np.ceil(df_adjusted['Bid_Amount'])
    
    return df_adjusted

def add_strategic_noise(df, noise_types=['round_breaks', 'psychological']):
    """
    Add strategic noise to break common bidding patterns.
    """
    df_noise = df.copy()
    
    if 'round_breaks' in noise_types:
        # Avoid round numbers (5, 10, 15, 20, etc.)
        for idx, row in df_noise.iterrows():
            bid = row['Bid_Amount']
            if bid % 5 == 0 and bid > 5:  # If it's a round number
                # Add small random offset
                offset = np.random.choice([-0.5, -0.3, 0.3, 0.5])
                df_noise.loc[idx, 'Bid_Amount'] = max(1, np.ceil(bid + offset))
    
    if 'psychological' in noise_types:
        # Use psychological pricing (e.g., 9.5 instead of 10)
        for idx, row in df_noise.iterrows():
            bid = row['Bid_Amount']
            if bid >= 10 and np.random.random() < 0.3:  # 30% chance for high-value players
                if bid == int(bid):  # If it's a whole number
                    df_noise.loc[idx, 'Bid_Amount'] = max(1, np.ceil(bid - 0.5))
    
    return df_noise

def main():
    parser = argparse.ArgumentParser(description='Apply anti-parity adjustments to auction bids')
    parser.add_argument('--bids', required=True, help='Input CSV file with bids')
    parser.add_argument('--out', required=True, help='Output CSV file for adjusted bids')
    parser.add_argument('--variance', type=float, default=0.15, help='Variance factor (default: 0.15 = ±15%)')
    parser.add_argument('--min-bid', type=float, default=1.0, help='Minimum bid amount')
    parser.add_argument('--max-budget-pct', type=float, default=0.8, help='Max budget percentage for single bid')
    parser.add_argument('--no-noise', action='store_true', help='Skip strategic noise application')
    
    args = parser.parse_args()
    
    # Load bids
    if not Path(args.bids).exists():
        print(f"Error: Input file {args.bids} not found")
        return 1
    
    df = pd.read_csv(args.bids)
    print(f"Loaded {len(df)} bids from {args.bids}")
    print(f"Original total: {df['Bid_Amount'].sum():.1f}")
    
    # Apply anti-parity adjustments
    df_adjusted = apply_anti_parity(
        df, 
        variance_factor=args.variance,
        min_bid=args.min_bid,
        max_budget_pct=args.max_budget_pct
    )
    
    # Apply strategic noise unless disabled
    if not args.no_noise:
        df_adjusted = add_strategic_noise(df_adjusted)
    
    # Create output directory if needed
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    
    # Save adjusted bids
    df_adjusted.to_csv(args.out, index=False)
    
    print(f"Adjusted total: {df_adjusted['Bid_Amount'].sum():.1f}")
    print(f"Average variance: {df_adjusted['Variance_Applied'].mean():.1%}")
    print(f"Saved {len(df_adjusted)} adjusted bids to {args.out}")
    
    # Show some statistics
    print("\nAdjustment Summary:")
    print(f"  Bids increased: {(df_adjusted['Bid_Amount'] > df_adjusted['Original_Bid']).sum()}")
    print(f"  Bids decreased: {(df_adjusted['Bid_Amount'] < df_adjusted['Original_Bid']).sum()}")
    print(f"  Bids unchanged: {(df_adjusted['Bid_Amount'] == df_adjusted['Original_Bid']).sum()}")
    
    return 0

if __name__ == '__main__':
    exit(main())