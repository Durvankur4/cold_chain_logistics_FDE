import os
import hashlib
import json
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
import pypdf

from pinecone import Pinecone, ServerlessSpec
from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_core.documents import Document


script_dir = Path(__file__).resolve().parent
root_dir = script_dir.parent
load_dotenv(root_dir / '.env')

pinecone_api = os.getenv(PINECONE_API_KEY)

if not pinecone_api :
    raise ValueError("Missing pinecone key")

cache_dir = root_dir / 'data' / 'cache'
cache_dir.mkdir(parents=True, exist_ok=True)
HASH_CACHE_FILE = cache_dir / 'ingestion_hash_cache.json'

hash_cache = {}

if HASH_CACHE_FILE.exists():
    try:
        with open(HASH_CACHE_FILE,'r') as f :
            hash_cache = json.load(f)
    except Exception: 
        hash_cache = {}

local_model_target = os.getenv('Local_Embedding_Model','BAAI/bge-m3').strip()
print(f"launching {local_model_target}")

from langchain_huggingface import HuggingFaceEmbedings
embedings = HuggingFaceEmbedings(
    model_name = local_model_target
    model_kwargs = {'device' : "cpu"}
)
INDEX_NAME = 'fde_sop_index_local'
TARGET_DIMENTION = 1024


-----------

print(f'connecting to the pinecone index [{INDEX_NAME}]')
pc = Pinecone(api_key = pinecone_api)
existing_indexes = pc.list_indexes().names()

if INDEX_NAME in existing_indexes:
    desc = pc.describe_index(INDEX_NAME)
    if desc.dimension != TARGET_DIMENSION:
        print(f"⚠️ Fixing tracking: Purging mismatched {desc.dimension} dim index...")
        pc.delete_index(INDEX_NAME)
        existing_indexes = [name for name in existing_indexes if name != INDEX_NAME]

if INDEX_NAME not in existing_indexes:
    print(f"Creating isolated target index: {INDEX_NAME} ({TARGET_DIMENSION} Dim)...")
    pc.create_index(
        name=INDEX_NAME,
        dimension=TARGET_DIMENSION,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1")
    )

index_client = pc.Index(INDEX_NAME)
vector_store = PineconeVectorStore(index_name=INDEX_NAME, embedding=embeddings)