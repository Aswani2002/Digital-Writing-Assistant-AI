import requests
import json

def test_translation():
    url = 'http://127.0.0.1:8000/translate/'
    client = requests.session()

    try:
        # Step 1: GET request to retrieve CSRF token
        response = client.get(url)
        if 'csrftoken' in client.cookies:
            csrftoken = client.cookies['csrftoken']
            print(f"DEBUG: Found CSRF token: {csrftoken}")
        else:
            print("WARNING: No CSRF token found in cookies. This might fail.")
            print(f"DEBUG: Cookies found: {client.cookies.get_dict()}")
            csrftoken = ''

        data = {
            'source_text': 'Hello world',
            'src_lang': 'en',
            'dest_lang': 'es'
        }
        headers = {
            'Content-Type': 'application/json',
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': csrftoken,
            'Referer': url
        }

        # Step 2: POST request with CSRF token
        response = client.post(url, json=data, headers=headers)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            json_response = response.json()
            if json_response.get('status') == 'success' and 'translated_text' in json_response:
                print("SUCCESS: Translation endpoint is working.")
                print(f"Translated Text: {json_response['translated_text']}")
            else:
                print("FAILURE: Endpoint returned success but invalid data.")
                print(json_response)
        else:
            print("FAILURE: Endpoint returned non-200 status.")
            print(f"Response Body (First 500 chars): {response.text[:500]}")

    except requests.exceptions.ConnectionError:
        print("ERROR: Could not connect to the server. Is it running on port 8000?")

if __name__ == "__main__":
    test_translation()
