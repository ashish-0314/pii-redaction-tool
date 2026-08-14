import argparse
from presidio_analyzer import AnalyzerEngine
from faker import Faker
import docx

# All PII entity types to detect and redact
ENTITIES = [
    'PERSON', 'EMAIL_ADDRESS', 'PHONE_NUMBER', 'ORGANIZATION',
    'LOCATION', 'US_SSN', 'CREDIT_CARD', 'DATE_TIME', 'IP_ADDRESS'
]

def get_fake_value(entity_type, faker_instance):
    """Return a realistic fake replacement for a detected PII entity type.
    
    To add a new PII type, add a new elif branch here and return a Faker value.
    Example: elif entity_type == 'AADHAAR': return faker_instance.numerify('#### #### ####')
    """
    if entity_type == 'PERSON':
        return faker_instance.name()
    elif entity_type == 'EMAIL_ADDRESS':
        return faker_instance.email()
    elif entity_type == 'PHONE_NUMBER':
        return faker_instance.phone_number()
    elif entity_type == 'ORGANIZATION':
        return faker_instance.company()
    elif entity_type == 'LOCATION':
        # Locations can be cities, countries, or street addresses.
        # Using city() as a safe, readable substitute.
        return faker_instance.city()
    elif entity_type == 'US_SSN':
        return faker_instance.ssn()
    elif entity_type == 'CREDIT_CARD':
        return faker_instance.credit_card_number()
    elif entity_type == 'DATE_TIME':
        # Redact all dates (including generic ones) to ensure DOBs are never missed.
        return faker_instance.date().replace("-", "/")
    elif entity_type == 'IP_ADDRESS':
        return faker_instance.ipv4()
    else:
        return f"[{entity_type}]"

def build_pii_map(text, analyzer, faker_instance, pii_map):
    """Analyze a text block and populate the global pii_map with {original: fake} pairs."""
    if not text.strip():
        return

    results = analyzer.analyze(text=text, language='en', entities=ENTITIES)
    # Sort by score descending to prefer high-confidence matches first
    results = sorted(results, key=lambda r: r.score, reverse=True)

    for result in results:
        entity_type = result.entity_type
        original = text[result.start:result.end]
        if entity_type not in pii_map:
            pii_map[entity_type] = {}
        if original not in pii_map[entity_type]:
            pii_map[entity_type][original] = get_fake_value(entity_type, faker_instance)

def apply_pii_map(text, pii_map):
    """Replace all known PII values in a text string using the pii_map."""
    for entity_map in pii_map.values():
        for original, replacement in entity_map.items():
            text = text.replace(original, replacement)
    return text

def redact_paragraph(para, analyzer, faker_instance, pii_map):
    """Redact PII from a paragraph while PRESERVING run-level formatting (bold, italic, fonts).
    
    Strategy:
    1. Analyze the full paragraph text to discover PII (for context-aware detection).
    2. Apply replacements at the individual run level to preserve rich text formatting.
       This handles PII within a single run. PII spanning run boundaries is an edge case
       that would require a more complex character-offset-based approach.
    """
    full_text = para.text
    if not full_text.strip():
        return 0

    # First pass: analyze full paragraph text for better context-aware NER
    build_pii_map(full_text, analyzer, faker_instance, pii_map)

    # Second pass: apply replacements run-by-run to preserve bold/italic/font formatting
    changed = False
    for run in para.runs:
        if run.text:
            new_run_text = apply_pii_map(run.text, pii_map)
            if new_run_text != run.text:
                run.text = new_run_text
                changed = True

    return 1 if changed else 0

def process_document(input_path, output_path):
    print(f"Loading document: {input_path}")
    doc = docx.Document(input_path)

    print("Initializing NLP models (spaCy en_core_web_lg — may take a few seconds)...")
    analyzer = AnalyzerEngine()
    faker_instance = Faker()
    Faker.seed(42)  # Fixed seed for reproducible fake data

    # Global map ensures the same PII always maps to the same fake value across the document
    # e.g. "Rashi Patil" -> "John Doe" consistently throughout
    pii_map = {}
    total_modified = 0

    print("Processing body paragraphs...")
    for para in doc.paragraphs:
        total_modified += redact_paragraph(para, analyzer, faker_instance, pii_map)

    print("Processing table cells...")
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    total_modified += redact_paragraph(para, analyzer, faker_instance, pii_map)

    total_pii_instances = sum(len(v) for v in pii_map.values())
    print(f"\n[SUCCESS] Redaction complete!")
    print(f"   Unique PII values found & replaced : {total_pii_instances}")
    print(f"   PII types detected                 : {list(pii_map.keys())}")
    print(f"   Paragraphs modified                : {total_modified}")
    print(f"\nSaving redacted document to: {output_path}")
    doc.save(output_path)
    print("Done!")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description="Redact PII from a .docx file using Microsoft Presidio + Faker.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python redact_pii.py --input document.docx --output document_redacted.docx
        """
    )
    parser.add_argument("--input",  required=True, help="Path to the input .docx file")
    parser.add_argument("--output", required=True, help="Path to save the redacted .docx file")
    args = parser.parse_args()
    process_document(args.input, args.output)
