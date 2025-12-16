import base64
import json
import re
from pathlib import Path
from groq import Groq
from config import Config

def encode_image_to_base64(image_path):
    """Convert image file to base64 string."""
    with open(image_path, 'rb') as image_file:
        return base64.standard_b64encode(image_file.read()).decode('utf-8')

def get_image_media_type(image_path):
    """Get the media type based on file extension."""
    ext = Path(image_path).suffix.lower()
    media_types = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.webp': 'image/webp'
    }
    return media_types.get(ext, 'image/jpeg')

def extract_cin_data(front_image_path, back_image_path):
    """
    Extract CIN data from front and back images using Groq Vision API.
    
    Args:
        front_image_path: Path to the front side image of the CIN
        back_image_path: Path to the back side image of the CIN
    
    Returns:
        dict: Extracted CIN data
    """
    client = Groq(api_key=Config.GROQ_API_KEY)
    
    # Encode both images
    front_base64 = encode_image_to_base64(front_image_path)
    back_base64 = encode_image_to_base64(back_image_path)
    
    front_media_type = get_image_media_type(front_image_path)
    back_media_type = get_image_media_type(back_image_path)
    
    # Create the extraction prompt
    extraction_prompt = """Analyze these two images of a Malagasy National ID Card (CIN - Carte d'Identité Nationale).
    
The first image is the FRONT of the card, the second is the BACK.

Extract ALL information and return it as a valid JSON object with these exact keys:
{
    "cin_number": "the LAHARANA number from the front (format: XXXXXXXXXXXX)",
    "name": "ANARANA / Nom value",
    "first_name": "FANAMPIN' ANARANA / Prénoms value",
    "birth_date": "TERAKA TAMIN'NY date",
    "birth_place": "TAO value (full location including CR and DIST)",
    "address": "FONENANA / Domicile value from back",
    "district": "BORIBORITANY / Arrondissement value from back",
    "profession": "ASA ATAO / Profession value from back",
    "father_name": "RAY NITERAKA / Père value from back",
    "mother_name": "RENY NITERAKA / Mère value from back",
    "issue_date": "TAMIN'NY date from back (when the card was issued)",
    "issue_place": "NATAO TAO / Fait à value from back",
    "card_number": "N° value from back (top right corner)"
}

IMPORTANT:
- Return ONLY the JSON object, no other text
- Use null for any field that cannot be read or is not visible
- Keep original text as written (including Malagasy words)
- For dates, keep the original format (e.g., "05 Novembra 2003")
"""

    try:
        response = client.chat.completions.create(
            model=Config.GROQ_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": extraction_prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{front_media_type};base64,{front_base64}"
                            }
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{back_media_type};base64,{back_base64}"
                            }
                        }
                    ]
                }
            ],
            temperature=0.1,
            max_tokens=1024
        )
        
        # Parse the response
        content = response.choices[0].message.content
        
        # Try to extract JSON from the response
        # Sometimes the model might include markdown code blocks
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            json_str = json_match.group()
            data = json.loads(json_str)
            return {
                'success': True,
                'data': data
            }
        else:
            return {
                'success': False,
                'error': 'Could not parse JSON from response',
                'raw_response': content
            }
            
    except json.JSONDecodeError as e:
        return {
            'success': False,
            'error': f'JSON parsing error: {str(e)}',
            'raw_response': content if 'content' in locals() else None
        }
    except Exception as e:
        return {
            'success': False,
            'error': f'API error: {str(e)}'
        }

def extract_from_single_image(image_path, side='front'):
    """
    Extract CIN data from a single image (for testing or partial extraction).
    
    Args:
        image_path: Path to the CIN image
        side: 'front' or 'back'
    
    Returns:
        dict: Extracted data
    """
    client = Groq(api_key=Config.GROQ_API_KEY)
    
    image_base64 = encode_image_to_base64(image_path)
    media_type = get_image_media_type(image_path)
    
    if side == 'front':
        prompt = """Extract the following from this FRONT side of a Malagasy CIN:
        - cin_number (LAHARANA)
        - name (ANARANA)
        - first_name (FANAMPIN' ANARANA)
        - birth_date (TERAKA TAMIN'NY)
        - birth_place (TAO)
        
        Return as JSON only."""
    else:
        prompt = """Extract the following from this BACK side of a Malagasy CIN:
        - address (FONENANA)
        - district (BORIBORITANY)
        - profession (ASA ATAO)
        - father_name (RAY NITERAKA)
        - mother_name (RENY NITERAKA)
        - issue_date (TAMIN'NY)
        - issue_place (NATAO TAO)
        - card_number (N°)
        
        Return as JSON only."""
    
    try:
        response = client.chat.completions.create(
            model=Config.GROQ_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{media_type};base64,{image_base64}"
                            }
                        }
                    ]
                }
            ],
            temperature=0.1,
            max_tokens=512
        )
        
        content = response.choices[0].message.content
        json_match = re.search(r'\{[\s\S]*\}', content)
        
        if json_match:
            return {
                'success': True,
                'data': json.loads(json_match.group())
            }
        return {
            'success': False,
            'error': 'Could not parse response'
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }
