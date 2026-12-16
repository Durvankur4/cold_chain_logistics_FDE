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

