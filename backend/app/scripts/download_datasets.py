import os
import requests
from pathlib import Path

def download_datasets():
    data_dir = Path("data/historic")
    data_dir.mkdir(parents=True, exist_ok=True)
    
    # We will just create synthetic CSV files for training instead of downloading gigabytes of data.
    # In a real enterprise setup, this script would pull from S3, BigQuery, or Kaggle.
    
    csv_file = data_dir / "fraud_transactions_v1.csv"
    if not csv_file.exists():
        print("Generating synthetic historical transactions dataset...")
        with open(csv_file, "w") as f:
            f.write("id,amount,currency,timestamp,user_id,merchant_id,is_fraud\n")
            f.write("tx_1,150.00,USD,2023-01-01T12:00:00Z,u_1,m_1,0\n")
            f.write("tx_2,9500.00,USD,2023-01-01T12:05:00Z,u_2,m_2,1\n")
            f.write("tx_3,25.00,USD,2023-01-01T12:10:00Z,u_3,m_3,0\n")
            f.write("tx_4,10500.00,USD,2023-01-01T12:15:00Z,u_4,m_4,1\n")
            
        print(f"Created {csv_file}")
    else:
        print(f"Dataset already exists at {csv_file}")

if __name__ == "__main__":
    download_datasets()
