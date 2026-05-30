"""
Risk Detection Engine
Risk Level:  Low (Score >= 60), Medium (40 <= Score < 60), High (Score < 40)
Risk Index:  100 - FinalScore (clamped 0-100)
"""

def detect_risk_level(final_score):
    if final_score >= 60:
        return 'Low'
    elif final_score >= 40:
        return 'Medium'
    else:
        return 'High'


def calculate_risk_index(final_score):
    """Academic Risk Scoring Index: 0 (no risk) to 100 (maximum risk)."""
    index = 100 - final_score
    return round(max(0, min(100, index)), 2)
