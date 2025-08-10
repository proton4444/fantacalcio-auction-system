import argparse, pandas as pd, numpy as np

def risk_adjust_row(r, risk_tolerance):
    # Baselines from your data columns; fallbacks if missing
    conv = float(r.get("Convenienza_Today", r.get("Convenienza", 1.0)))
    fvm  = float(r.get("FVM", 30))
    price= float(r.get("Market_Price", 5))

    # Simple risk proxy: expensive players + low role flexibility = higher downside
    roles = str(r.get("Role","")).split(";")
    polyvalence = len([x for x in roles if x])  # 1..3+
    scarcity_boost = 1.0
    for rare in ["E","M","T"]:  # Mantra-scarce roles
        if rare in roles: scarcity_boost += 0.06

    # Volatility proxy: price/fvm ratio & single-role penalty
    vol = (price / max(fvm,1)) * (1.15 if polyvalence<=1 else 1.0)

    # Risk curves
    rt = risk_tolerance.lower()
    k = {"conservative":0.35, "standard":0.25, "experimental":0.15}[rt]
    penalty = k * vol
    premium = 0.12 * (polyvalence-1)  # reward for flexibility

    adj = conv * (1 - penalty) * (1 + premium) * scarcity_boost
    return max(0.01, adj)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--risk_tolerance", choices=["conservative","standard","experimental"], default="standard")
    args = ap.parse_args()
    df = pd.read_excel(args.input) if args.input.endswith(".xlsx") else pd.read_csv(args.input)
    df["Convenienza_RiskAdj"] = df.apply(lambda r: risk_adjust_row(r, args.risk_tolerance), axis=1)
    df.to_csv(args.output, index=False)
    print("Wrote", args.output, "rows:", len(df))

if __name__=="__main__": main()