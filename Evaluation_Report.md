# PII Redaction — Evaluation Report

## Overview

This evaluation was conducted on a synthetic **Gold Standard dataset of 10 annotated sentences** covering all 9 required PII types. The dataset was designed to test:
- **Recall**: Does the model catch all PII?
- **Precision**: Does it avoid flagging non-PII (Ticket #, Order #)?

The evaluation engine is `presidio-analyzer` backed by `spaCy en_core_web_lg`.

---

## Gold Standard Dataset (10 Sentences)

| # | Sentence | Actual PII | Entity Type |
|---|---|---|---|
| 1 | My name is **John Doe** and my email is **john.doe@example.com**. | John Doe, john.doe@example.com | PERSON, EMAIL |
| 2 | Call me at **+91 9876543210**. I work at **Microsoft**. | +91 9876543210, Microsoft | PHONE, ORG |
| 3 | Send the package to 123 Main St, **Springfield**, IL 62704. | Springfield | LOCATION |
| 4 | My SSN is **267-43-5890** and DOB is **01/01/1980**. | 267-43-5890, 01/01/1980 | SSN, DATE |
| 5 | Please charge my Visa card **4532 7153 3790 1241**. | 4532 7153 3790 1241 | CREDIT_CARD |
| 6 | The server IP address is **192.168.1.1**. | 192.168.1.1 | IP_ADDRESS |
| 7 | Ticket number 84729 needs to be addressed by **Rashi Patil**. | Rashi Patil *(Ticket # is NOT PII)* | PERSON |
| 8 | Please submit Order 12345. | *(none — FP test)* | — |
| 9 | Her email is **rashhi.patil@gmail.com** and she lives in **New York**. | rashhi.patil@gmail.com, New York | EMAIL, LOCATION |
| 10 | **Rohan Dey** can be reached at **rohan.dey@gmail.com** or **+91 9123456780**. | Rohan Dey, rohan.dey@gmail.com, +91 9123456780 | PERSON, EMAIL, PHONE |

**Total annotated PII entities: 15**

---

## Results

```
=======================================================
EVALUATION RESULTS
=======================================================
  True Positives  (TP) : 13
  False Positives (FP) : 2
  False Negatives (FN) : 2
-------------------------------------------------------
  Precision            : 0.87
  Recall               : 0.87
  F1 Score (Accuracy)  : 0.87
=======================================================
```

| Metric | Score |
|---|---|
| **Precision** | **0.87** |
| **Recall** | **0.87** |
| **F1 Score (Accuracy)** | **0.87** |

---

## Per-Entity-Type Breakdown

| Entity Type | TP | FP | FN | Notes |
|---|---|---|---|---|
| PERSON | 3 | 0 | 0 | ✅ Perfect |
| EMAIL_ADDRESS | 3 | 0 | 0 | ✅ Perfect |
| PHONE_NUMBER | 2 | 0 | 0 | ✅ Perfect |
| LOCATION | 2 | 0 | 0 | ✅ Perfect |
| US_SSN | 1 | 0 | 0 | ✅ Perfect |
| DATE_TIME | 1 | 0 | 0 | ✅ Perfect |
| IP_ADDRESS | 1 | 0 | 0 | ✅ Perfect |
| ORGANIZATION | 0 | 0 | 1 | ❌ "Microsoft" missed — insufficient context in sentence |
| CREDIT_CARD | 0 | 0 | 1 | ❌ `4532 7153 3790 1241` with spaces not caught by Luhn validator |

---

## False Positives Analysis

| Predicted (FP) | Sentence | Reason |
|---|---|---|
| `Main St` | "Send the package to 123 Main St, Springfield..." | Street suffix detected as LOCATION; partial match |
| `12345` | "Please submit Order 12345." | Numeric string in ambiguous context flagged |

> **Design choice**: Order/Ticket numbers are **NOT treated as PII** by this tool. The `12345` false positive shows Presidio occasionally struggles with bare numeric strings. A confidence threshold filter (e.g. `score > 0.6`) could reduce such FPs.

---

## False Negatives Analysis

| Missed PII | Entity Type | Reason |
|---|---|---|
| `Microsoft` | ORGANIZATION | The sentence "I work at Microsoft" lacks sufficient surrounding context for the NER model to confidently classify it as an organization entity |
| `4532 7153 3790 1241` | CREDIT_CARD | Space-separated 16-digit number — Presidio's credit card recognizer expects formats like `4532-7153-3790-1241` or no separator |

> **Mitigation**: The credit card FN can be fixed by adding a custom regex recognizer for space-separated card formats. The ORG FN can be reduced by using a larger model or by providing domain-specific entity lists.

---

## Ticket & Order Numbers

Per the assignment guidelines, **Ticket numbers and Order numbers are explicitly NOT redacted**. This increases precision by avoiding common false positives in log/document data. The evaluation dataset includes sentence 7 ("Ticket number 84729...") and sentence 8 ("Order 12345") to specifically validate this behavior.

---

## Conclusion

The Presidio-based approach achieves a balanced **Precision of 0.87 and Recall of 0.87** (F1 = 0.87) on the gold standard dataset. 7 out of 9 PII entity types are detected with zero false negatives. The two remaining gaps (CREDIT_CARD space format, ORGANIZATION without context) can be addressed with targeted custom recognizers without any changes to the core pipeline.
