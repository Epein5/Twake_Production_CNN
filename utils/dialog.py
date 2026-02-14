from config import settings
import os
import requests
import json
import re

def clean_json_response(response_text):
    """Clean and extract JSON from LLM response"""
    try:
        # First try to parse as-is
        return json.loads(response_text)
    except json.JSONDecodeError:
        pass
    
    # Try to extract JSON from response
    # Look for JSON block between ```json and ``` or between { and }
    json_patterns = [
        r'```json\s*(\{.*?\})\s*```',
        r'```\s*(\{.*?\})\s*```',
        r'(\{.*?\})',
    ]
    
    for pattern in json_patterns:
        match = re.search(pattern, response_text, re.DOTALL)
        if match:
            try:
                json_str = match.group(1)
                # Clean common issues
                json_str = re.sub(r'//.*?$', '', json_str, flags=re.MULTILINE)  # Remove comments
                json_str = re.sub(r',\s*}', '}', json_str)  # Remove trailing commas
                json_str = re.sub(r',\s*]', ']', json_str)  # Remove trailing commas in arrays
                return json.loads(json_str)
            except json.JSONDecodeError:
                continue
    
    # If all fails, create a simple fallback
    print(f"Failed to parse JSON response: {response_text[:200]}...")
    return {
        "script": [
            {
                "video": "Hoina_ho_sere.mp4",
                "speaker": "Sere",
                "text": "होइन हो सेरे,, आज त रमाइलो कुरा गरौँ नि मुजी!"
            },
            {
                "video": "sere_blue_talking.mp4",
                "speaker": "Blue",
                "text": "हो नि सेरे! [excited] के कुरा गर्ने त?"
            },
            {
                "video": "all_three_black_shadow.mp4",
                "speaker": "Sarki",
                "text": "रमाइलो भयो नि मुजी! [laughs]"
            }
        ]
    }

def generate_llm_response(prompt):
    # Retrieve the API key from environment variable
    api_key = settings.AZURE_API_KEY

    endpoint = "https://grow-me82mm7z-eastus2.services.ai.azure.com/models/chat/completions?api-version=2024-05-01-preview"

    # Set up the headers for the API request
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    # Define the payload for the chat completion
    payload = {
        "messages": [
            {
                "role": "system",
                "content": "तिमी एक Nepali comedy writer हौ। तिमीले tech interview topics बारे तीन जना साथीहरूको झगडा जस्तो skit लेख्छौ। तिम्रो comedy style: एउटाले गलत technical fact भन्छ, अर्काले गाली दिँदै correct गर्छ, तेस्रोले अझ confuse गर्छ। Natural Nepali बोलीमा लेख, forced नबनाउ। Output always valid JSON."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "max_completion_tokens": 4096,
        "temperature": 0.85,
        "top_p": 1,
        "frequency_penalty": 0,
        "presence_penalty": 0,
        "model": "grok-3"
    }

    # Make the API request
    response = requests.post(endpoint, headers=headers, data=json.dumps(payload))

    # Check the response
    if response.status_code == 200:
        result = response.json()
        raw_response = result["choices"][0]["message"]["content"]
        
        # Clean and validate JSON response
        try:
            cleaned_response = clean_json_response(raw_response)
            return json.dumps(cleaned_response, ensure_ascii=False)
        except Exception as e:
            print(f"Error processing response: {e}")
            # Return fallback response
            fallback = {
                "script": [
                    {
                        "video": "Hoina_ho_sere.mp4",
                        "speaker": "Sere",
                        "text": "होइन हो सेरे,, आज त रमाइलो कुरा गरौँ नि मुजी!"
                    },
                    {
                        "video": "sere_blue_talking.mp4",
                        "speaker": "Blue",
                        "text": "हो नि सेरे! [excited] के कुरा गर्ने त?"
                    },
                    {
                        "video": "all_three_black_shadow.mp4",
                        "speaker": "Sarki",
                        "text": "रमाइलो भयो नि मुजी! [laughs]"
                    }
                ]
            }
            return json.dumps(fallback, ensure_ascii=False)
    else:
        return f"Error: {response.status_code} - {response.text}"

