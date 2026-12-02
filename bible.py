import requests
from datetime import date

headers = {
    "X-YVP-App-Key": "API-key-here"
}

def get_available_bibles():
  url = "https://api.youversion.com/v1/bibles"
  params = {
      "language_ranges[]": "en",
      "page_size": 99,
      "all_available": "true"
  }
  response = requests.get(url, headers=headers, params=params)
  response.raise_for_status()
  with open("available_bibles.txt", "w") as f:
    for bible in response.json()["data"]:
      f.write(f"{bible['id']} {bible['abbreviation']}\n")

def get_votd():
  day = date.today().timetuple().tm_yday
  bible_id_paths = {"AMP": 1588, "TPT": 1849} # Acquired from get_available_bibles()

  votd_url = f"https://api.youversion.com/v1/verse-of-the-days/{day}"
  response = requests.get(votd_url, headers=headers)
  response.raise_for_status() # Raise an exception if the HTTP request was unsuccessful
  passage_id = response.json().get("passage_id")

  references, verses = [], []
  for _, id in bible_id_paths.items():
    verse_url = f"https://api.youversion.com/v1/bibles/{id}/passages/{passage_id}"
    response = requests.get(verse_url, headers=headers)
    response.raise_for_status()
    verse = response.json().get("content")
    reference = response.json().get("reference")
    verses.append(verse)
    references.append(reference)

  for verse, reference in zip(verses, references):
    print(f"Verse: {verse}")
    print(f"Reference: {reference}")

if __name__ == "__main__":
  # get_available_bibles()
  get_votd()