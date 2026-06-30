import os
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

def generate_synthetic_kyc():
    output_dir = Path("data/kyc")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    docs = [
        ("user_1001_id.pdf", "KYC Document: User 1001\nType: Passport\nStatus: Verified\nRisk Level: Low"),
        ("user_1002_id.pdf", "KYC Document: User 1002\nType: Driver's License\nStatus: Verified\nRisk Level: Medium\nNote: Address mismatch detected previously."),
        ("user_1003_id.pdf", "KYC Document: User 1003\nType: National ID\nStatus: Pending Manual Review\nRisk Level: High\nNote: Document appears digitally altered.")
    ]
    
    for filename, content in docs:
        filepath = output_dir / filename
        c = canvas.Canvas(str(filepath), pagesize=letter)
        c.drawString(100, 750, "CONFIDENTIAL KYC DOCUMENT")
        
        y_pos = 700
        for line in content.split('\n'):
            c.drawString(100, y_pos, line)
            y_pos -= 20
            
        c.save()
        print(f"Generated {filepath}")

if __name__ == "__main__":
    generate_synthetic_kyc()
