import argparse
from presidio_analyzer import AnalyzerEngine
from faker import Faker
import docx

def get_fake_value(entity_type, faker_instance):
    if entity_type == 'PERSON':
        return faker_instance.name()
    elif entity_type == 'EMAIL_ADDRESS':
        return faker_instance.email()
    elif entity_type == 'PHONE_NUMBER':
        return faker_instance.phone_number()
    elif entity_type == 'ORGANIZATION':
        return faker_instance.company()
    elif entity_type == 'LOCATION':
        # locations could be countries, cities, or addresses. 
        # Using city for simplicity, or address.
        return faker_instance.city() 
    elif entity_type == 'US_SSN':
        return faker_instance.ssn()
    elif entity_type == 'CREDIT_CARD':
        return faker_instance.credit_card_number()
    elif entity_type == 'DATE_TIME':
        return faker_instance.date().replace("-", "/")
    elif entity_type == 'IP_ADDRESS':
        return faker_instance.ipv4()
    else:
        return f"[{entity_type}]"

def redact_text(text, analyzer, faker_instance, pii_map):
    if not text.strip():
        return text

    # Analyze the text for PII
    results = analyzer.analyze(text=text, language='en', entities=[
        'PERSON', 'EMAIL_ADDRESS', 'PHONE_NUMBER', 'ORGANIZATION',
        'LOCATION', 'US_SSN', 'CREDIT_CARD', 'DATE_TIME', 'IP_ADDRESS'
    ])
    
    # Sort results in reverse order so replacements don't affect subsequent indices
    results = sorted(results, key=lambda x: x.start, reverse=True)
    
    new_text = text
    for result in results:
        original_pii = text[result.start:result.end]
        entity_type = result.entity_type
        
        # We only map string matches to maintain consistency across the document
        if entity_type not in pii_map:
            pii_map[entity_type] = {}
            
        if original_pii not in pii_map[entity_type]:
            pii_map[entity_type][original_pii] = get_fake_value(entity_type, faker_instance)
            
        replacement = pii_map[entity_type][original_pii]
        
        # Replace in string
        new_text = new_text[:result.start] + replacement + new_text[result.end:]
        
    return new_text

def process_document(input_path, output_path):
    print(f"Loading document: {input_path}")
    doc = docx.Document(input_path)
    
    print("Initializing NLP models...")
    analyzer = AnalyzerEngine()
    faker_instance = Faker()
    Faker.seed(42) # For reproducible fake data
    
    # Global map to ensure consistency (e.g., John Doe is always Peter Parker)
    pii_map = {}
    
    print("Processing paragraphs...")
    for para in doc.paragraphs:
        if para.text:
            redacted = redact_text(para.text, analyzer, faker_instance, pii_map)
            if redacted != para.text:
                para.text = redacted
                
    print("Processing tables...")
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    if para.text:
                        redacted = redact_text(para.text, analyzer, faker_instance, pii_map)
                        if redacted != para.text:
                            para.text = redacted
                            
    print(f"Saving redacted document to: {output_path}")
    doc.save(output_path)
    print("Done!")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Redact PII from a docx file")
    parser.add_argument("--input", required=True, help="Path to input docx file")
    parser.add_argument("--output", required=True, help="Path to output redacted docx file")
    args = parser.parse_args()
    
    process_document(args.input, args.output)
