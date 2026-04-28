import subprocess
import sys

def install_dependencies():
    print("Installing python dependencies...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "spacy", "nltk", "sentence-transformers", "fastcoref", "faster-whisper", "fastapi", "uvicorn", "python-multipart", "aiofiles", "pytest", "pytest-mock", "httpx", "pytest-asyncio"])

def download_spacy_model():
    print("Downloading SpaCy model 'en_core_web_md'...")
    subprocess.check_call([sys.executable, "-m", "spacy", "download", "en_core_web_md"])

def download_nltk_data():
    import nltk
    print("Downloading NLTK data...")
    nltk.download('punkt_tab')
    nltk.download('averaged_perceptron_tagger_eng')
    nltk.download('wordnet')

if __name__ == "__main__":
    install_dependencies()
    download_spacy_model()
    download_nltk_data()
    print("Project initialization complete.")
