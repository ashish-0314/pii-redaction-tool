from presidio_analyzer import AnalyzerEngine

# ---------------------------------------------------------------------------
# Synthetic Gold Standard Dataset
# Each item has a 'text' and a list of 'entities' with their type and exact
# value as they appear in the text. This is the ground truth for evaluation.
# ---------------------------------------------------------------------------
eval_data = [
    {
        "text": "My name is John Doe and my email is john.doe@example.com.",
        "entities": [
            {"type": "PERSON",        "value": "John Doe"},
            {"type": "EMAIL_ADDRESS", "value": "john.doe@example.com"}
        ]
    },
    {
        "text": "Call me at +91 9876543210. I work at Microsoft.",
        "entities": [
            {"type": "PHONE_NUMBER",  "value": "+91 9876543210"},
            {"type": "ORGANIZATION",  "value": "Microsoft"}
        ]
    },
    {
        "text": "Send the package to 123 Main St, Springfield, IL 62704.",
        "entities": [
            {"type": "LOCATION", "value": "Springfield"}   # Presidio detects city-level
        ]
    },
    {
        "text": "My SSN is 267-43-5890 and my date of birth is 01/01/1980.",
        "entities": [
            {"type": "US_SSN",    "value": "267-43-5890"},
            {"type": "DATE_TIME", "value": "01/01/1980"}
        ]
    },
    {
        "text": "Please charge my Visa card 4532 7153 3790 1241.",
        "entities": [
            {"type": "CREDIT_CARD", "value": "4532 7153 3790 1241"}
        ]
    },
    {
        "text": "The server IP address is 192.168.1.1. We need to reboot it.",
        "entities": [
            {"type": "IP_ADDRESS", "value": "192.168.1.1"}
        ]
    },
    {
        "text": "Ticket number 84729 needs to be addressed by Rashi Patil.",
        "entities": [
            {"type": "PERSON", "value": "Rashi Patil"}
            # Ticket number 84729 is NOT PII — testing that we don't flag it
        ]
    },
    {
        "text": "Please submit Order 12345.",
        "entities": []  # False positive test: no PII here
    },
    {
        "text": "Her email is rashhi.patil@gmail.com and she lives in New York.",
        "entities": [
            {"type": "EMAIL_ADDRESS", "value": "rashhi.patil@gmail.com"},
            {"type": "LOCATION",      "value": "New York"}
        ]
    },
    {
        "text": "Rohan Dey can be reached at rohan.dey@gmail.com or +91 9123456780.",
        "entities": [
            {"type": "PERSON",        "value": "Rohan Dey"},
            {"type": "EMAIL_ADDRESS", "value": "rohan.dey@gmail.com"},
            {"type": "PHONE_NUMBER",  "value": "+91 9123456780"}
        ]
    }
]

ENTITIES = [
    'PERSON', 'EMAIL_ADDRESS', 'PHONE_NUMBER', 'ORGANIZATION',
    'LOCATION', 'US_SSN', 'CREDIT_CARD', 'DATE_TIME', 'IP_ADDRESS'
]

def evaluate():
    analyzer = AnalyzerEngine()

    true_positives  = 0
    false_positives = 0
    false_negatives = 0
    per_type_stats  = {}  # For per-entity-type breakdown

    print("Running evaluation on Gold Standard dataset...\n")

    for item in eval_data:
        text           = item["text"]
        actual_entities = item["entities"]
        actual_values  = [e["value"] for e in actual_entities]

        results = analyzer.analyze(text=text, language='en', entities=ENTITIES)
        predicted_values = [text[r.start:r.end] for r in results]

        # Track per-type stats
        for e in actual_entities:
            t = e["type"]
            if t not in per_type_stats:
                per_type_stats[t] = {"tp": 0, "fp": 0, "fn": 0}

        # Compute TP and FP
        for pred in predicted_values:
            match = any(pred in act or act in pred for act in actual_values)
            if match:
                true_positives += 1
                # Find the matching entity type
                for e in actual_entities:
                    if pred in e["value"] or e["value"] in pred:
                        per_type_stats.setdefault(e["type"], {"tp":0,"fp":0,"fn":0})["tp"] += 1
                        break
            else:
                false_positives += 1
                print(f"  [FP] FALSE POSITIVE: '{pred}' in -> \"{text}\"")

        # Compute FN
        for act in actual_values:
            match = any(act in pred or pred in act for pred in predicted_values)
            if not match:
                false_negatives += 1
                etype = next((e["type"] for e in actual_entities if e["value"] == act), "?")
                per_type_stats.setdefault(etype, {"tp":0,"fp":0,"fn":0})["fn"] += 1
                print(f"  [FN] FALSE NEGATIVE: '{act}' ({etype}) missed in -> \"{text}\"")

    precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
    recall    = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
    f1_score  = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

    print("\n" + "="*55)
    print("EVALUATION RESULTS")
    print("="*55)
    print(f"  True Positives  (TP) : {true_positives}")
    print(f"  False Positives (FP) : {false_positives}")
    print(f"  False Negatives (FN) : {false_negatives}")
    print("-"*55)
    print(f"  Precision            : {precision:.2f}")
    print(f"  Recall               : {recall:.2f}")
    print(f"  F1 Score (Accuracy)  : {f1_score:.2f}")
    print("="*55)

    print("\nPER-TYPE BREAKDOWN:")
    print(f"  {'Entity Type':<20} {'TP':>4} {'FP':>4} {'FN':>4}")
    print(f"  {'-'*20} {'-'*4} {'-'*4} {'-'*4}")
    for etype, stats in sorted(per_type_stats.items()):
        print(f"  {etype:<20} {stats['tp']:>4} {stats['fp']:>4} {stats['fn']:>4}")

if __name__ == '__main__':
    evaluate()
