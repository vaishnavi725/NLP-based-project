"""Download and verify required NLTK datasets for the College FAQ Chatbot."""

import sys
from pathlib import Path

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

NLTK_DATA_DIR = Path(sys.prefix) / "nltk_data"

RESOURCES = [
    ("punkt", ["tokenizers/punkt", "tokenizers/punkt.zip"]),
    ("punkt_tab", ["tokenizers/punkt_tab", "tokenizers/punkt_tab.zip"]),
    ("stopwords", ["corpora/stopwords", "corpora/stopwords.zip"]),
    ("wordnet", ["corpora/wordnet", "corpora/wordnet.zip"]),
    ("omw-1.4", ["corpora/omw-1.4", "corpora/omw-1.4.zip"]),
]


def _resource_exists(lookup_paths: list[str]) -> bool:
    for path in lookup_paths:
        try:
            nltk.data.find(path)
            return True
        except LookupError:
            continue
    return False


def setup_nltk() -> bool:
    """Download all required NLTK resources into the virtual environment and verify them."""
    NLTK_DATA_DIR.mkdir(parents=True, exist_ok=True)
    if str(NLTK_DATA_DIR) not in nltk.data.path:
        nltk.data.path.insert(0, str(NLTK_DATA_DIR))

    all_ok = True
    for resource, lookup_paths in RESOURCES:
        try:
            nltk.download(resource, download_dir=str(NLTK_DATA_DIR), quiet=True)
            if not _resource_exists(lookup_paths):
                raise LookupError(f"Resource '{resource}' could not be located after download.")
            print(f"{resource} downloaded successfully")
        except Exception as error:
            print(f"Error downloading {resource}: {error}")
            all_ok = False

    if all_ok:
        tokens = word_tokenize("Testing NLTK courses and admissions!")
        _ = stopwords.words("english")
        lemma = WordNetLemmatizer().lemmatize("courses")
        print(f"Functional NLP check passed (tokens={len(tokens)}, lemma('courses')='{lemma}')")

    return all_ok


if __name__ == "__main__":
    success = setup_nltk()
    if not success:
        raise SystemExit(1)
