# Output Directory Structure

This directory contains all generated files and results from the auction preparation system.

## Folder Structure

### `/bids`
Contains all generated bid files for auction rounds:
- `sealed_bids_round1.csv` - Primary sealed bid file with 28 player selections
- Future bid files for subsequent rounds

### `/reports`
Contains analysis reports and summaries:
- Player analysis reports
- Budget allocation summaries
- Performance metrics
- Strategy effectiveness reports

### `/simulations`
Contains simulation results and scenario analysis:
- Monte Carlo simulation results
- Alternative strategy comparisons
- Risk assessment outputs
- What-if scenario analyses

## File Access

The frontend interface (`auction_visualization.html`) automatically reads from:
- `output/bids/sealed_bids_round1.csv` for current auction data
- Additional files can be integrated as needed

## Integration Notes

- All Python scripts now save outputs to appropriate subfolders
- Frontend components reference the organized structure
- Easy to extend for new features and analysis types
- Maintains clean separation between input data and generated outputs