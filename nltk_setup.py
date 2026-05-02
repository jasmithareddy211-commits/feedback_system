import textblob
import nltk

try:
    nltk.download('punkt')
    nltk.download('punkt_tab')
    nltk.download('brown')
    nltk.download('wordnet')
    nltk.download('averaged_perceptron_tagger')
    print("NLTK data downloaded successfully.")
except Exception as e:
    print(f"Error downloading NLTK data: {e}")
