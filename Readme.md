# How to Run 
git clone https://github.com/gautamyadav2022/Store-Monitoring_Assignment.git
cd Store-Monitoring

# Install dependencies
python -m venv .venv
source .venv/bin/activate  # on Mac/Linux
pip install -r requirements.txt

# Load initial data 
python seed.py ./csv_folder

# Start Server 
python main.py

# Use the API

Trigger report: POST http://127.0.0.1:8000/trigger_report
Get report: GET http://127.0.0.1:8000/get_report?