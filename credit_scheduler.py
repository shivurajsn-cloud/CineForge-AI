import json
from credit_scanner import scan_credit_policies

def daily_review():
    return {"mode": "policy_review_only", "claim_requests_sent": 0,
            "review": scan_credit_policies()}

if __name__ == "__main__":
    print(json.dumps(daily_review(), indent=2))
