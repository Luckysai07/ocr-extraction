import os
import argparse
import json
from dotenv import load_dotenv
from src.sarvam_client import SarvamClient

def main():
    # Load environment variables
    load_dotenv()
    
    api_key = os.getenv("SARVAM_API_KEY")
    if not api_key:
        print("Error: SARVAM_API_KEY not found in environment variables.")
        print("Please create a .env file with your API key.")
        return

    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Process a document using Sarvam AI OCR.")
    parser.add_argument("file_path", help="Path to the image or PDF file to process")
    parser.add_argument("--output", help="Optional path to save the JSON output", default=None)
    args = parser.parse_args()

    file_path = args.file_path
    if not os.path.exists(file_path):
        print(f"Error: File not found at {file_path}")
        return

    try:
        client = SarvamClient(api_key)
        result = client.process_document(file_path)
        
        # Format the output as JSON
        json_output = json.dumps(result, indent=4)
        
        # Print to console
        print("\n--- JSON Output ---\n")
        print(json_output)
        
        # Save to file if requested
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(json_output)
            print(f"\nOutput saved to {args.output}")

    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
