from sentence_transformers import SentenceTransformer

# Load the model (will download automatically)
model = SentenceTransformer('all-mpnet-base-v2')

# Optional: save it locally
model.save('models/all-mpnet-base-v2')
