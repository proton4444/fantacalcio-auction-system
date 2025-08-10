import argparse, pandas as pd

MODULES = {
    "4-2-3-1": ["Dd","Dc","Dc","Ds","M","M","W","T","W","A","Pc"],
    "4-4-2":   ["Dd","Dc","Dc","Ds","E","M","C","E","A","Pc","Pc"],
    "3-5-2":   ["Dc","Dc","Dc","E","M","C","C","E","T","Pc","Pc"],
}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--players", default="output/bids/sealed_bids_round1.csv")
    ap.add_argument("--modules", default="4-2-3-1,4-4-2")
    ap.add_argument("--topk", type=int, default=3)
    ap.add_argument("--out", required=True)
    df = pd.read_excel(ap.parse_args().players) if ap.parse_args().players.endswith(".xlsx") else pd.read_csv(ap.parse_args().players)

    # prefer risk-adjusted convenienza if present
    score = "Convenienza_RiskAdj" if "Convenienza_RiskAdj" in df.columns else "Convenienza_Today"
    df[score] = pd.to_numeric(df[score], errors="coerce").fillna(1.0)

    rows=[]
    for m in [x.strip() for x in ap.parse_args().modules.split(",")]:
        needs = MODULES.get(m, [])
        for role in needs:
            # polyvalence: players containing the role in their Role list
            subset = df[df["Role"].astype(str).str.contains(role)]
            subset = subset.copy()
            # bonus for polyvalence
            subset["poly_bonus"]=subset["Role"].astype(str).apply(lambda s: 0.05*(s.count(";")))
            subset["score_final"]=subset[score]*(1+subset["poly_bonus"])
            top = subset.sort_values("score_final", ascending=False).head(ap.parse_args().topk)
            for _,r in top.iterrows():
                rows.append({
                    "Module": m, "RoleNeed": role, "Player": r.get("Player"),
                    "Team": r.get("Team"), "Roles": r.get("Role"),
                    "Score": round(float(r["score_final"]),3)
                })
    out=pd.DataFrame(rows)
    out.to_csv(ap.parse_args().out, index=False)
    print("Wrote", ap.parse_args().out, "rows:", len(out))
if __name__=="__main__": main()