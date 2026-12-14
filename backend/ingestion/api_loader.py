import json
from pathlib import Path
import requests

class APILoader:
    def __init__(self, timeout=10):
        self.timeout = timeout

    def fetch_data(self, url):
        try:
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            print("API request timed out")
        except requests.exceptions.HTTPError as error:
            print("HTTP error:", error)
        except requests.exceptions.RequestException as error:
            print("API connection error:", error)
        return None

    def save_data(self, data, filename):
        output_dir = Path(__file__).resolve().parents[1] / "data" / "external"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / filename
        output_file.write_text(json.dumps(data, indent=4), encoding="utf-8")
        print("Saved:", output_file)

if __name__ == "__main__":
    api = APILoader()
    result = api.fetch_data("https://jsonplaceholder.typicode.com/users")
    if result is not None:
        api.save_data(result, "external_users.json")
        print("Total records:", len(result))
    else:
        print("No API data saved. Check internet connection and try again.")
