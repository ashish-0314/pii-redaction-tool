import json
from presidio_analyzer import AnalyzerEngine

# Synthetic Gold Standard Dataset
eval_data = [
    {
        "text": "My name is John Doe and my email is john.doe@example.com.",
        "entities": [
            {"type": "PERSON", "value": "John Doe"},
            {"type": "EMAIL_ADDRESS", "value": "john.doe@example.com"}
        ]
    },
    {
        "text": "Call me at +91 9876543210. I work at Microsoft.",
        "entities": [
            {"type": "PHONE_NUMBER", "value": "+91 9876543210"},
            {"type": "ORGANIZATION", "value": "Microsoft"}
        ]
    },
    {
        "text": "Send the package to 123 Main St, Springfield, IL 62704.",
        "entities": [
            {"type": "LOCATION", "value": "123 Main St, Springfield, IL 62704"}
        ]
    },
    {
        "text": "My SSN is 000-00-0000 and my date of birth is 01/01/1980.",
        "entities": [
            {"type": "US_SSN", "value": "000-00-0000"},
            {"type": "DATE_TIME", "value": "01/01/1980"}
        ]
    },
    {
        "text": "Please charge the visa card 4000 1234 5678 9010.",
        "entities": [
            {"type": "CREDIT_CARD", "value": "4000 1234 5678 9010"}
        ]
    },
    {
        "text": "The server IP is 192.168.1.1. We need to reboot it.",
        "entities": [
            {"type": "IP_ADDRESS", "value": "192.168.1.1"}
        ]
    },
    {
        "text": "Ticket number 84729 needs to be addressed by Rashi Patil.",
        "entities": [
            {"type": "PERSON", "value": "Rashi Patil"}
        ]
    },
    {
        "text": "Please submit Order 12345.",
        "entities": [] # Testing false positives
    },
    {
        "text": "Her email is rashhi.patil@gmail.com and she lives in New York.",
        "entities": [
            {"type": "EMAIL_ADDRESS", "value": "rashhi.patil@gmail.com"},
            {"type": "LOCATION", "value": "New York"}
        ]
    }
]

def evaluate():
    analyzer = AnalyzerEngine()
    
    true_positives = 0
    false_positives = 0
    false_negatives = 0
    total_actual = 0
    
    for item in eval_data:
        text = item["text"]
        actual_entities = item["entities"]
        
        # We only care about matching the value, Presidio sometimes gets the exact type slightly off 
        # (e.g. ORGANIZATION vs PERSON if ambiguous) but let's evaluate strictly.
        actual_values = [e["value"] for e in actual_entities]
        total_actual += len(actual_values)
        
        results = analyzer.analyze(text=text, language='en', entities=[
            'PERSON', 'EMAIL_ADDRESS', 'PHONE_NUMBER', 'ORGANIZATION',
            'LOCATION', 'US_SSN', 'CREDIT_CARD', 'DATE_TIME', 'IP_ADDRESS'
        ])
        
        predicted_values = []
        for res in results:
            predicted_values.append(text[res.start:res.end])
            
        # Compute TP, FP, FN
        for val in predicted_values:
            # simple check: if the predicted string is a substring or superstring of actual, count as match
            match = False
            for act_val in actual_values:
                if val in act_val or act_val in val:
                    match = True
                    break
            if match:
                true_positives += 1
            else:
                false_positives += 1
                
        for act_val in actual_values:
            match = False
            for val in predicted_values:
                if act_val in val or val in act_val:
                    match = True
                    break
            if not match:
                false_negatives += 1
                
    precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
    recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
    
    # Using F1 as a proxy for Accuracy since pure accuracy is hard to define on token spans
    f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    print(f"Total True Positives: {true_positives}")
    print(f"Total False Positives: {false_positives}")
    print(f"Total False Negatives: {false_negatives}")
    print(f"Precision: {precision:.2f}")
    print(f"Recall: {recall:.2f}")
    print(f"Accuracy (F1 Score): {f1_score:.2f}")

if __name__ == '__main__':
    evaluate()
