# Auction Preparation Workflow

This document outlines the complete workflow for preparing and managing fantasy football auction data.

## Quick Start

1. **Configure Settings**
   ```bash
   # Edit config.yaml to set budget, modules, and preferences
   ```

2. **Generate Auction Bids**
   ```bash
   python auction_prep.py
   ```
   - Outputs: `output/bids/sealed_bids_round1.csv`

3. **View Results**
   ```bash
   python -m http.server 8000
   # Open: http://localhost:8000/auction_visualization.html
   ```

## File Organization

### Core Files
- `auction_prep.py` - Main auction preparation script
- `convenienza_calculator.py` - Convenienza calculation engine
- `config.yaml` - Configuration settings
- `auction_visualization.html` - Web dashboard

### Data Structure
```
data/
├── Quotazioni_Fantacalcio_Stagione_2025_26.xlsx  # Source data
└── quotazioni_normalized.xlsx                     # Processed data

output/
├── bids/
│   └── sealed_bids_round1.csv                     # Generated bids
├── reports/                                       # Analysis reports
└── simulations/                                   # Simulation results
```

## Development Workflow

1. **Modify Strategy**: Edit `auction_prep.py` or `convenienza_calculator.py`
2. **Test Changes**: Run `python auction_prep.py`
3. **Review Results**: Check `output/bids/sealed_bids_round1.csv`
4. **Visualize**: Open dashboard at `http://localhost:8000/auction_visualization.html`

## Adding New Features

### New Analysis Reports
- Save to `output/reports/`
- Update dashboard to load new data

### Simulation Results
- Save to `output/simulations/`
- Integrate with visualization as needed

### Additional Bid Rounds
- Generate new CSV files in `output/bids/`
- Follow naming convention: `sealed_bids_round{N}.csv`

## Integration Notes

- All output files are automatically organized
- Frontend reads from structured output directories
- Easy to extend for new analysis types
- Clean separation between source and generated data