# Fantacalcio Auction System

A sophisticated **convenienza-driven** fantasy football auction preparation system that optimizes player selection based on value analysis and strategic bidding.

## 🚀 Features

- **Convenienza Algorithm**: Advanced value calculation considering market price, FVM, and performance metrics
- **Strategic Bidding**: Automated bid generation with priority-based allocation
- **Web Dashboard**: Interactive visualization of auction results and player analysis
- **Organized Output**: Structured folder system for reports, simulations, and bid files
- **Configurable Strategy**: Flexible module-based team formation (4-2-3-1, 4-4-2, 3-5-2)

## 📊 Quick Start

### Prerequisites
- Python 3.8+
- Excel file with player quotations

### Installation

```bash
# Clone the repository
git clone https://github.com/proton4444/fantacalcio-auction-system.git
cd fantacalcio-auction-system

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install pandas openpyxl pyyaml
```

### Usage

1. **Configure Settings**
   ```bash
   # Edit config.yaml to set budget, modules, and preferences
   ```

2. **Generate Auction Bids**
   ```bash
   python auction_prep.py
   ```

3. **View Results**
   ```bash
   python -m http.server 8000
   # Open: http://localhost:8000/auction_visualization.html
   ```

## 📁 Project Structure

```
├── auction_prep.py              # Main auction preparation script
├── convenienza_calculator.py    # Convenienza calculation engine
├── config.yaml                  # Configuration settings
├── auction_visualization.html   # Web dashboard
├── data/
│   ├── Quotazioni_*.xlsx       # Source player data
│   └── quotazioni_normalized.xlsx
├── output/
│   ├── bids/                   # Generated bid files
│   ├── reports/                # Analysis reports
│   └── simulations/            # Simulation results
├── MANTRA_AUCTION_GUIDE.md     # Detailed strategy guide
└── WORKFLOW.md                 # Development workflow
```

## 🎯 Convenienza Algorithm

The system uses a sophisticated **convenienza** (convenience/value) calculation:

- **Premium Players** (≥1.0): 2.5x to 4.5x price multiplier
- **Good Players** (≥0.8): 1.8x to 2.5x price multiplier
- **Fair Players** (≥0.6): 1.2x to 1.8x price multiplier
- **Poor Players** (<0.6): 0.5x to 1.2x price multiplier

Additional factors:
- **Polyvalence Bonus**: Multiple position capability
- **FVM Factor**: Fantasy value metrics
- **Team Factor**: Top team bonus

## 📈 Dashboard Features

- **Budget Analysis**: Real-time budget allocation and utilization
- **Player Grid**: Interactive filtering by priority and convenienza
- **Statistics Overview**: Key metrics and performance indicators
- **Strategy Highlights**: Convenienza-driven insights

## ⚙️ Configuration

Edit `config.yaml` to customize:

```yaml
budget: 400                    # Total auction budget
budget_cap: 400               # Maximum budget limit
max_gk: 2                     # Maximum goalkeepers
polyvalence_bonus: 0.1        # Bonus for multi-position players

modules:
  primary: "4-2-3-1"          # Primary formation
  backup: "4-4-2"             # Backup formation
```

## 🔄 Development Workflow

1. **Modify Strategy**: Edit calculation algorithms
2. **Test Changes**: Run `python auction_prep.py`
3. **Review Results**: Check `output/bids/sealed_bids_round1.csv`
4. **Visualize**: Open dashboard for analysis

## 📊 Output Files

- **`output/bids/sealed_bids_round1.csv`**: 28 optimized player bids
- **Dashboard**: Interactive web interface for analysis
- **Reports**: Detailed strategy and performance analysis

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

## 🎮 Fantasy Football Strategy

This system implements advanced fantasy football auction strategies:

- **Value-based Selection**: Focus on undervalued players
- **Strategic Bidding**: Optimized bid amounts for maximum success
- **Role Coverage**: Ensure complete team formation
- **Budget Management**: Efficient credit allocation

---

**Ready for your next fantasy football auction!** 🏆